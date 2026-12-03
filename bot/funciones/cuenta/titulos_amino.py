"""Títulos de verdad de AltAmino (los de colores que salen en el perfil) para quien gana premios
importantes: vencer al Dragón, completar la colección, ganar el reto semanal o la temporada.

Para ponerlos, la cuenta de Bigotes tiene que ser curadora o líder, y el staff tiene que
encender el ajuste titulos-amino. Mientras no, los títulos ganados se apuntan en una lista de
espera (tabla titulos_amino) y se ponen todos el día que se encienda: nadie pierde los suyos.

Cuidado: AltAmino guarda los títulos como una lista entera (edit_titles la reemplaza), así que
antes de añadir uno se leen los que ya tiene la persona, para no borrar los que puso el staff.
"""

import logging

log = logging.getLogger("bot")

#los títulos fijos: (texto, color)
DRAGON = ("Vencedor del dragón", "#B05AF0")
COLECCIONISTA = ("Coleccionista de mobs", "#2E9E4F")
ARQUITECTO = ("Artista de la semana", "#E0A23A")
CAMPEON_COLOR = "#F2C230"
#AltAmino no deja tener muchos: si se pasa, se quitan los más viejos que puso Bigotes
MAX_TITULOS = 20
#cuántos se ponen en cada vuelta del vigilante (para no hacer muchas peticiones de golpe)
POR_VUELTA = 5


def campeon(nombre_temporada: str) -> tuple[str, str]:
    """El título del ganador de una temporada: "Campeón de diciembre de 2026"."""
    return f"Campeón de {nombre_temporada}", CAMPEON_COLOR


def pedir(db, com_id, user_id: str, titulo: tuple[str, str]) -> None:
    """Apunta un título para ponérselo a alguien (una sola vez el mismo título)."""
    texto, color = titulo
    db.ejecutar("INSERT OR IGNORE INTO titulos_amino (com_id, user_id, titulo, color) VALUES (?, ?, ?, ?)",
                (str(com_id), user_id, texto, color))


def pendientes(db, cantidad: int = POR_VUELTA) -> list[tuple[str, str, str, str]]:
    """Los que faltan por poner: (comunidad, usuario, título, color), los más viejos primero."""
    filas = db.filas("SELECT com_id, user_id, titulo, color FROM titulos_amino WHERE puesto = 0 "
                     "ORDER BY rowid LIMIT ?", (cantidad,))
    return [(f["com_id"], f["user_id"], f["titulo"], f["color"]) for f in filas]


def _marcar(db, com_id, user_id: str, titulo: str) -> None:
    db.ejecutar("UPDATE titulos_amino SET puesto = 1 WHERE com_id = ? AND user_id = ? AND titulo = ?",
                (str(com_id), user_id, titulo))


def juntar(actuales: list[dict], titulo: str, color: str) -> list[dict] | None:
    """La lista de títulos con el nuevo añadido al final. None si ya lo tenía."""
    if any(t.get("title") == titulo for t in actuales):
        return None
    nueva = [{"title": t.get("title"), "color": t.get("color")} for t in actuales if t.get("title")]
    nueva.append({"title": titulo, "color": color})
    return nueva[-MAX_TITULOS:]


async def poner_pendientes(db, cliente_de, encendido=lambda com_id: True,
                           adaptar=lambda com_id, texto: texto) -> int:
    """Pone los títulos que faltan. cliente_de(com_id) da el cliente de esa comunidad,
    encendido(com_id) dice si allí está encendido y adaptar(com_id, texto) lo dice con las palabras
    de su tema («Coleccionista de personajes» en Sonic). Devuelve cuántos ha puesto. Si AltAmino no
    deja (Bigotes no es staff), se quedan para otra vez."""
    puestos = 0
    for com_id, user_id, titulo, color in pendientes(db):
        if not encendido(com_id):
            continue
        sub_client = cliente_de(com_id)
        try:
            perfil = await sub_client.get_user_info(user_id)
            actuales = (perfil.extensions or {}).get("customTitles") or []
            nueva = juntar(actuales, adaptar(com_id, titulo), color)
            if nueva is not None:
                respuesta = await sub_client.edit_titles(user_id, [{t["title"]: t["color"]} for t in nueva])
                if isinstance(respuesta, dict) and respuesta.get("api:statuscode", 0) != 0:
                    raise PermissionError(respuesta.get("api:message") or respuesta.get("api:statuscode"))
        except Exception as error:
            log.warning("No pude poner el título «%s» (¿es Bigotes staff?): %s", titulo, error)
            break
        _marcar(db, com_id, user_id, titulo)
        puestos += 1
        log.info("Título «%s» puesto en el perfil de %s", titulo, user_id)
    return puestos
