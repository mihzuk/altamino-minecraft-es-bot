"""El check-in diario de Bigotes en sus comunidades, como cualquier miembro: así suma días
seguidos y sube de nivel en AltAmino.

Se intenta una vez al día por comunidad (lo hace el vigilante). Vaya bien o mal, el día queda
apuntado: si AltAmino no lo acepta, no se insiste hasta el día siguiente.
"""

from bot.nucleo import tiempo

CLAVE = "checkin_hecho:"


def toca(db, com_id) -> bool:
    """Si aún no lo ha intentado hoy en esa comunidad (con la fecha de la comunidad)."""
    return db.ajuste(CLAVE + str(com_id)) != tiempo.hoy().isoformat()


def apuntar(db, com_id) -> None:
    db.guardar_ajuste(CLAVE + str(com_id), tiempo.hoy().isoformat())


def minutos_zona() -> int:
    """La diferencia de la hora de la comunidad con la UTC, en minutos (Colombia: -300)."""
    momento = tiempo.ahora()
    #sin zona de la comunidad, la del ordenador
    if momento.tzinfo is None:
        momento = momento.astimezone()
    return int(momento.utcoffset().total_seconds() // 60)


def resultado(respuesta: dict) -> tuple[bool, int | None]:
    """(si fue bien, días seguidos si AltAmino los dice) a partir de la respuesta."""
    bien = (respuesta or {}).get("api:statuscode", 0) == 0
    dias = None
    for clave in ("consecutiveCheckInDays", "checkInHistory"):
        valor = (respuesta or {}).get(clave)
        if isinstance(valor, int):
            dias = valor
        elif isinstance(valor, dict) and isinstance(valor.get("consecutiveCheckInDays"), int):
            dias = valor["consecutiveCheckInDays"]
    return bien, dias
