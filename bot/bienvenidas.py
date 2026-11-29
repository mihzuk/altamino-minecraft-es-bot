"""Bienvenida en el muro a quien entra en la comunidad.

AltAmino no avisa al bot cuando alguien se une a la comunidad, así que cada pocos minutos se
mira la lista de miembros recientes (viene ordenada del más nuevo al más antiguo) y se
compara con los que ya se habían visto, guardados en la base de datos.
"""

from datetime import datetime, timezone

from bot.db import BaseDeDatos

#cuántos miembros recientes se miran cada vez
CANTIDAD = 25
#como mucho tantas bienvenidas por vuelta, por si entra mucha gente de golpe
MAX_POR_VUELTA = 10
#a quien entró hace más de esto no se le da la bienvenida (solo se apunta): por si la lista
#trae a alguien antiguo, que no se lleve un "bienvenido" fuera de tiempo
ANTIGUEDAD_MAXIMA = 2 * 86400


def _entro_hace(perfil: dict, ahora: float) -> float | None:
    """Segundos desde que entró en la comunidad (createdTime), o None si no se sabe."""
    creado = perfil.get("createdTime")
    if not creado:
        return None
    try:
        fecha = datetime.fromisoformat(str(creado).replace("Z", "+00:00"))
    except ValueError:
        return None
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=timezone.utc)
    return ahora - fecha.timestamp()


def a_quien_saludar(db: BaseDeDatos, com_id, perfiles: list[dict], bot_id: str | None,
                    ahora: float) -> list[tuple[str, str | None]]:
    """De la lista de recientes, a quién hay que dar la bienvenida: (user_id, nick), del que
    entró antes al que entró después. Todos quedan apuntados como vistos.

    La primera vez que se mira una comunidad solo se apuntan, sin saludar a nadie.
    """
    primera_vez = not db.comunidad_vista(com_id)
    ids = [p.get("uid") for p in perfiles if p.get("uid") and p.get("uid") != bot_id]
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


async def miembros_recientes(sub_client, com_id, cantidad: int = CANTIDAD) -> list[dict]:
    ruta = f"/x{com_id}/s/user-profile?type=recent&start=0&size={cantidad}"
    respuesta = await sub_client.req.make_async_request("GET", ruta)
    return (await respuesta.json()).get("userProfileList", [])


async def comentar_en_muro(sub_client, com_id, user_id: str, texto: str) -> None:
    """La librería no trae esta función: se pide directamente al servidor."""
    datos = {"content": texto, "mediaList": [], "eventSource": "UserProfileView"}
    await sub_client.req.make_async_request("POST", f"/x{com_id}/s/user-profile/{user_id}/comment", datos)
