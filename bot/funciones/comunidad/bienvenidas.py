"""Bienvenida en el muro a quien entra en la comunidad.

AltAmino no avisa al bot cuando alguien se une a la comunidad, así que cada pocos minutos se
mira la lista de miembros recientes (viene ordenada del más nuevo al más antiguo) y se
compara con los que ya se habían visto, guardados en la base de datos.
"""

from bot import textos
from bot.funciones.comunidad import equipo, normas
from bot.nucleo import temas
from bot.nucleo.db import BaseDeDatos
from bot.nucleo.tiempo import leer_fecha_iso

#cuántos miembros recientes se miran cada vez
CANTIDAD = 25
#como mucho tantas bienvenidas por vuelta, por si entra mucha gente de golpe
MAX_POR_VUELTA = 10
#a quien entró hace más de esto no se le da la bienvenida (solo se apunta): por si la lista
#trae a alguien antiguo, que no se lleve un "bienvenido" fuera de tiempo
ANTIGUEDAD_MAXIMA = 2 * 86400


def _entro_hace(perfil: dict, ahora: float) -> float | None:
    """Segundos desde que entró en la comunidad (createdTime), o None si no se sabe."""
    creado = leer_fecha_iso(perfil.get("createdTime"))
    return None if creado is None else ahora - creado


def a_quien_saludar(db: BaseDeDatos, com_id, perfiles: list[dict], bot_id: str | None,
                    ahora: float) -> list[tuple[str, str | None]]:
    """De la lista de recientes, a quién hay que dar la bienvenida: (user_id, nick), del que
    entró antes al que entró después. Todos quedan apuntados como vistos.

    La primera vez que se mira una comunidad solo se apuntan, sin saludar a nadie.
    """
    primera_vez = not db.comunidad_vista(com_id)
    ids = [p["uid"] for p in perfiles if p.get("uid") and p["uid"] != bot_id]
    nuevos = db.miembros_no_vistos(com_id, ids)
    db.marcar_miembros_vistos(com_id, ids)
    if primera_vez:
        return []
    saludar = []
    #la lista viene del más nuevo al más antiguo: se saluda en el orden en que entraron
    for perfil in reversed(perfiles):
        uid = perfil.get("uid")
        if uid not in nuevos:
            continue
        hace = _entro_hace(perfil, ahora)
        if hace is not None and hace > ANTIGUEDAD_MAXIMA:
            continue
        saludar.append((uid, perfil.get("nickname")))
    return saludar[-MAX_POR_VUELTA:]


async def mensaje(db, ajustes, sub_client, com_id, nick: str | None, en_muro: bool) -> str:
    """La bienvenida completa: las normas (con su enlace si el staff lo puso con !config normas)
    y el staff actual. en_muro elige la versión del muro o la del chat."""
    actual = await equipo.actual(sub_client, com_id)
    plantilla = textos.bienvenida_muro if en_muro else textos.bienvenida
    de_la_comunidad = ajustes.de(com_id)
    return plantilla(textos.nombre(nick), normas.lista(db, com_id, temas.de(de_la_comunidad).carpeta),
                     de_la_comunidad.valor("normas"),
                     actual.lideres, actual.curadores)
