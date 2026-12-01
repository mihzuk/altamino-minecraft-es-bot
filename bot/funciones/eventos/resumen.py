"""El resumen semanal: cada domingo por la tarde Bigotes publica lo mejor de la semana en el
chat que elija el staff (!resumen aquí): los más activos, cuántos han llegado, los cumpleaños
que vienen y los más ricos en esmeraldas.

Para saber quién ha sido el más activo de la semana se cuentan los mensajes por semana (la
semana de lunes a domingo, con la hora de la comunidad).
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from bot.funciones.comunidad import cumpleanos
from bot.nucleo import tiempo

#el día y la hora a la que se publica (6 = domingo)
DIA_PUBLICACION = 6
HORA_PUBLICACION = 20
PUESTOS = 5
#claves de ajustes por comunidad: el chat donde se publica y la última semana publicada
CLAVE_CHAT = "resumen_chat:"
CLAVE_HECHO = "resumen_hecho:"


def semana(dia: date | None = None) -> str:
    """La semana de un día como "2026-W48" (por defecto, la de hoy en la comunidad)."""
    anio, numero, _ = (dia or tiempo.hoy()).isocalendar()
    return f"{anio}-W{numero:02d}"


def inicio_de_semana(ahora: datetime | None = None) -> int:
    """El lunes de esta semana a las 00:00 (hora de la comunidad), en segundos."""
    ahora = ahora or tiempo.ahora()
    lunes = (ahora - timedelta(days=ahora.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return int(lunes.timestamp())


def contar_mensaje(db, com_id, user_id: str, nickname: str | None) -> None:
    db.ejecutar(
        "INSERT INTO actividad_semanal (com_id, user_id, semana, nickname, mensajes) VALUES (?, ?, ?, ?, 1) "
        "ON CONFLICT (com_id, user_id, semana) DO UPDATE SET mensajes = mensajes + 1, "
        "nickname = COALESCE(excluded.nickname, actividad_semanal.nickname)",
        (str(com_id), user_id, semana(), nickname),
    )
    #y a qué hora, para saber cuándo hay más gente (!estadisticas)
    db.ejecutar(
        "INSERT INTO actividad_horas (com_id, semana, hora, mensajes) VALUES (?, ?, ?, 1) "
        "ON CONFLICT (com_id, semana, hora) DO UPDATE SET mensajes = mensajes + 1",
        (str(com_id), semana(), tiempo.ahora().hour),
    )


@dataclass
class Resumen:
    semana: str
    #(user_id, nick, mensajes) de los más activos
    activos: list[tuple[str, str | None, int]] = field(default_factory=list)
    mensajes: int = 0
    nuevos: int = 0
    #(nick, cuándo) de los cumpleaños de los próximos 7 días
    cumples: list[tuple[str | None, str]] = field(default_factory=list)
    #(nick, esmeraldas) de los más ricos
    ricos: list[tuple[str | None, int]] = field(default_factory=list)

    @property
    def vacio(self) -> bool:
        return not self.activos and not self.nuevos and not self.cumples


def de_la_semana(db, com_id) -> Resumen:
    actual = semana()
    activos = db.filas(
        "SELECT user_id, nickname, mensajes FROM actividad_semanal WHERE com_id = ? AND semana = ? "
        "ORDER BY mensajes DESC LIMIT ?", (str(com_id), actual, PUESTOS))
    total = db.fila("SELECT COALESCE(SUM(mensajes), 0) AS n FROM actividad_semanal WHERE com_id = ? AND semana = ?",
                    (str(com_id), actual))["n"]
    nuevos = db.fila("SELECT COUNT(*) AS n FROM miembros_vistos WHERE com_id = ? AND visto >= ?",
                     (str(com_id), inicio_de_semana()))["n"]
    hoy = tiempo.hoy()
    cumples = [(c.nickname, cumpleanos.cuando(faltan, hoy))
               for c, faltan in cumpleanos.proximos(db.cumples(com_id), hoy)]
    ricos = [(u.nickname, u.esmeraldas) for u in db.mejores(com_id, "esmeraldas", 3)]
    return Resumen(actual, [(f["user_id"], f["nickname"], f["mensajes"]) for f in activos], total, nuevos,
                   cumples, ricos)


def chat(db, com_id) -> str | None:
    return db.ajuste(CLAVE_CHAT + str(com_id))


def poner_chat(db, com_id, chat_id: str | None) -> None:
    db.guardar_ajuste(CLAVE_CHAT + str(com_id), chat_id)


def toca_publicar(db) -> list[tuple[str, str]]:
    """(comunidad, chat) donde toca publicar ya el resumen: es domingo a partir de la hora y aún
    no se ha publicado esta semana. Queda marcado como publicado al devolverlo."""
    ahora = tiempo.ahora()
    if ahora.weekday() != DIA_PUBLICACION or ahora.hour < HORA_PUBLICACION:
        return []
    actual = semana()
    pendientes = []
    for clave, chat_id in db.ajustes_que_empiezan(CLAVE_CHAT).items():
        com_id = clave.removeprefix(CLAVE_CHAT)
        if db.ajuste(CLAVE_HECHO + com_id) == actual:
            continue
        db.guardar_ajuste(CLAVE_HECHO + com_id, actual)
        pendientes.append((com_id, chat_id))
    return pendientes
