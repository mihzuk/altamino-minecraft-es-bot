"""!botlog: el registro de moderación de Bigotes. Guarda unas horas lo que se escribe en los chats
de grupo y públicos donde está, para que el staff vea los mensajes borrados aunque Bigotes se
reinicie, y avisa de ellos en el chat del registro (el mismo de !modlog).

AltAmino no avisa cuando se borra un mensaje: en el historial del chat aparece con otro tipo y sin
texto (ver TIPOS_BORRADO). Por eso Bigotes revisa de vez en cuando el historial de los chats con
mensajes guardados y compara. Si algún día AltAmino manda el aviso, se aprovecha también.

Pasadas esas horas no queda nada: se borra lo guardado y Bigotes borra también del chat del
registro sus propios avisos (por eso se apuntan sus IDs en botlog_avisos).

Viene apagado (ajuste «botlog»). Al apagarlo se borra todo lo guardado. Lo de los chats privados
no se guarda: si llega a guardarse algo (al escribir no se sabe de qué tipo es el chat), se olvida
en la siguiente revisión.
"""

from dataclasses import dataclass

from bot.funciones.moderacion.borrados import TIPOS_BORRADO

HORAS_POR_DEFECTO = 24
HORAS_MAXIMAS = 24
#los textos muy largos se guardan cortados
MAX_TEXTO = 500
#cuántos borrados van en cada aviso del registro (el resto, en el siguiente)
POR_AVISO = 10
#cuántos chats se revisan en cada vuelta, los de mensajes más recientes primero
CHATS_POR_VUELTA = 15
#cuántos mensajes del historial se miran por chat
MENSAJES_HISTORIAL = 100
#cuántos avisos caducados borra del chat en cada vuelta, para no saturar AltAmino
AVISOS_POR_VUELTA = 20
#tipos de chat de AltAmino que se vigilan: 1 grupo, 2 público (0 es privado)
TIPOS_CHAT = (1, 2)


@dataclass(frozen=True)
class Borrado:
    chat_id: str
    message_id: str
    autor_id: str
    autor: str
    texto: str
    #cuándo se envió y cuándo vio Bigotes que estaba borrado (segundos)
    enviado: int
    borrado: int
    #True si lo quitó el staff o AltAmino; False si lo borró su autor
    por_moderacion: bool


def horas(valor: str | None) -> int:
    """Las horas que se guarda todo, del ajuste «botlog-horas», entre 1 y HORAS_MAXIMAS."""
    try:
        return max(1, min(int(valor or HORAS_POR_DEFECTO), HORAS_MAXIMAS))
    except ValueError:
        return HORAS_POR_DEFECTO


def guardar(db, com_id, chat_id: str, message_id: str | None, autor_id: str, autor: str,
            texto: str | None, enviado: int) -> None:
    """Un mensaje con texto que se acaba de escribir (sin texto no hay nada que recuperar)."""
    if not chat_id or not message_id or not texto:
        return
    db.ejecutar(
        "INSERT OR IGNORE INTO botlog_mensajes (com_id, chat_id, message_id, autor_id, autor, texto, enviado) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (str(com_id), chat_id, message_id, autor_id or "", autor or "", texto[:MAX_TEXTO], enviado))


def marcar(db, com_id, chat_id: str, message_id: str | None, por_moderacion: bool, ahora: int) -> Borrado | None:
    """Pasa un mensaje guardado a la lista de borrados. None si no lo tenía (o ya estaba)."""
    if not message_id:
        return None
    fila = db.fila("SELECT * FROM botlog_mensajes WHERE com_id = ? AND message_id = ?", (str(com_id), message_id))
    if fila is None or (chat_id and fila["chat_id"] != chat_id):
        return None
    borrado = Borrado(fila["chat_id"], message_id, fila["autor_id"], fila["autor"], fila["texto"],
                      fila["enviado"], ahora, por_moderacion)
    with db.transaccion():
        db.ejecutar(
            "INSERT OR IGNORE INTO botlog_borrados (com_id, chat_id, message_id, autor_id, autor, texto, enviado, "
            "borrado, por_moderacion) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (str(com_id), borrado.chat_id, message_id, borrado.autor_id, borrado.autor, borrado.texto,
             borrado.enviado, ahora, int(por_moderacion)))
        db.ejecutar("DELETE FROM botlog_mensajes WHERE com_id = ? AND message_id = ?", (str(com_id), message_id))
    return borrado


def revisar_historial(db, com_id, chat_id: str, mensajes: list[dict], ahora: int) -> list[Borrado]:
    """Los mensajes guardados que en el historial del chat ya salen borrados."""
    nuevos = []
    for mensaje in mensajes:
        tipo = mensaje.get("type")
        if tipo in TIPOS_BORRADO:
            borrado = marcar(db, com_id, chat_id, mensaje.get("messageId"), TIPOS_BORRADO[tipo], ahora)
            if borrado is not None:
                nuevos.append(borrado)
    return nuevos


def _borrado(fila) -> Borrado:
    return Borrado(fila["chat_id"], fila["message_id"], fila["autor_id"], fila["autor"], fila["texto"],
                   fila["enviado"], fila["borrado"], bool(fila["por_moderacion"]))


def sin_avisar(db, com_id, cantidad: int = POR_AVISO) -> list[Borrado]:
    """Los borrados que aún no se han contado en el registro, del más antiguo al más nuevo."""
    return [_borrado(f) for f in db.filas(
        "SELECT * FROM botlog_borrados WHERE com_id = ? AND avisado = 0 ORDER BY borrado, enviado LIMIT ?",
        (str(com_id), cantidad))]


def cuantos_sin_avisar(db, com_id) -> int:
    return db.fila("SELECT COUNT(*) AS n FROM botlog_borrados WHERE com_id = ? AND avisado = 0", (str(com_id),))["n"]


def marcar_avisados(db, com_id, borrados: list[Borrado]) -> None:
    with db.transaccion():
        for borrado in borrados:
            db.ejecutar("UPDATE botlog_borrados SET avisado = 1 WHERE com_id = ? AND message_id = ?",
                        (str(com_id), borrado.message_id))


def apuntar_avisos(db, com_id, chat_id: str, message_ids: list[str], ahora: int) -> None:
    """Los mensajes que mandó Bigotes al registro, para borrarlos del chat cuando caduquen."""
    with db.transaccion():
        for message_id in message_ids:
            db.ejecutar("INSERT OR IGNORE INTO botlog_avisos (com_id, chat_id, message_id, enviado) "
                        "VALUES (?, ?, ?, ?)", (str(com_id), chat_id, message_id, ahora))


def avisos_caducados(db, com_id, horas_guardado: int, ahora: int,
                     cantidad: int = AVISOS_POR_VUELTA) -> list[tuple[str, str]]:
    """(chat_id, message_id) de los avisos con más horas de las que se guarda, el más viejo primero."""
    return [(f["chat_id"], f["message_id"]) for f in db.filas(
        "SELECT chat_id, message_id FROM botlog_avisos WHERE com_id = ? AND enviado < ? ORDER BY enviado LIMIT ?",
        (str(com_id), ahora - horas_guardado * 3600, cantidad))]


def olvidar_aviso(db, com_id, message_id: str) -> None:
    db.ejecutar("DELETE FROM botlog_avisos WHERE com_id = ? AND message_id = ?", (str(com_id), message_id))


def ultimos(db, com_id, chat_id: str, cantidad: int) -> list[Borrado]:
    """Los últimos borrados de un chat, del más antiguo al más nuevo (para !borrados)."""
    filas = db.filas(
        "SELECT * FROM botlog_borrados WHERE com_id = ? AND chat_id = ? ORDER BY enviado DESC LIMIT ?",
        (str(com_id), chat_id, cantidad))
    return [_borrado(f) for f in reversed(filas)]


def chats_a_revisar(db, com_id, cantidad: int = CHATS_POR_VUELTA) -> list[str]:
    """Los chats con mensajes guardados, el de mensajes más recientes primero."""
    return [f["chat_id"] for f in db.filas(
        "SELECT chat_id, MAX(enviado) AS ultimo FROM botlog_mensajes WHERE com_id = ? "
        "GROUP BY chat_id ORDER BY ultimo DESC LIMIT ?", (str(com_id), cantidad))]


def olvidar_chats(db, com_id, chat_ids: list[str]) -> None:
    """Olvida todo lo de esos chats (los privados que se colaron)."""
    with db.transaccion():
        for chat_id in chat_ids:
            for tabla in ("botlog_mensajes", "botlog_borrados"):
                db.ejecutar(f"DELETE FROM {tabla} WHERE com_id = ? AND chat_id = ?", (str(com_id), chat_id))


def limpiar(db, com_id, horas_guardado: int, ahora: int) -> None:
    """Borra lo que tiene más horas de las que se guarda (los borrados, por cuándo se borraron)."""
    limite = ahora - horas_guardado * 3600
    with db.transaccion():
        db.ejecutar("DELETE FROM botlog_mensajes WHERE com_id = ? AND enviado < ?", (str(com_id), limite))
        db.ejecutar("DELETE FROM botlog_borrados WHERE com_id = ? AND borrado < ?", (str(com_id), limite))


def borrar_todo(db, com_id) -> None:
    """Al apagar !botlog: no queda nada guardado de esa comunidad (los avisos ya mandados se
    quedan en el chat del registro: ese historial es del staff)."""
    db.ejecutar("DELETE FROM botlog_avisos WHERE com_id = ?", (str(com_id),))
    olvidar_chats(db, com_id, [f["chat_id"] for f in db.filas(
        "SELECT chat_id FROM botlog_mensajes WHERE com_id = ? UNION SELECT chat_id FROM botlog_borrados WHERE com_id = ?",
        (str(com_id), str(com_id)))])


def cuantos(db, com_id) -> tuple[int, int]:
    """Cuántos mensajes y cuántos borrados hay guardados ahora."""
    mensajes = db.fila("SELECT COUNT(*) AS n FROM botlog_mensajes WHERE com_id = ?", (str(com_id),))["n"]
    borrados = db.fila("SELECT COUNT(*) AS n FROM botlog_borrados WHERE com_id = ?", (str(com_id),))["n"]
    return mensajes, borrados
