"""El check-in diario de Bigotes en sus comunidades, como cualquier miembro: así suma días
seguidos y sube de nivel en AltAmino. Después juega la lotería del check-in (las tarjetas de
monedas), también una vez al día, como haría una persona al tocarla en la app.

Se intenta una vez al día por comunidad (lo hace el vigilante). Vaya bien o mal, el día queda
apuntado: si AltAmino no lo acepta, no se insiste hasta el día siguiente.
"""

from bot.nucleo import tiempo

CLAVE = "checkin_hecho:"
#lo que salió en la lotería de hoy en cada comunidad ("2026-12-01:5"), para !monedas
CLAVE_LOTERIA = "loteria:"
CLAVE_ESTADO_LOTERIA = "loteria_estado:"

CHECKIN_PENDIENTE = "checkin_pendiente"
CHECKIN_FALLIDO = "checkin_fallido"
LOTERIA_PENDIENTE = "loteria_pendiente"
LOTERIA_FALLIDA = "loteria_fallida"
LOTERIA_JUGADA = "loteria_jugada"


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
    desfase = momento.utcoffset()
    return int(desfase.total_seconds() // 60) if desfase is not None else 0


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


def premio_loteria(respuesta: dict) -> tuple[bool, float | None]:
    """(si fue bien, monedas ganadas si AltAmino las dice) a partir de la respuesta."""
    respuesta = respuesta or {}
    if respuesta.get("api:statuscode", 0) != 0:
        return False, None
    valor = (respuesta.get("lotteryLog") or {}).get("awardValue")
    return True, float(valor) if isinstance(valor, (int, float)) else None


def apuntar_loteria(db, com_id, monedas: float | None) -> None:
    db.guardar_ajuste(CLAVE_LOTERIA + str(com_id), f"{tiempo.hoy().isoformat()}:{monedas if monedas is not None else ''}")
    registrar_estado_loteria(db, com_id, LOTERIA_JUGADA)


def loteria_de_hoy(db, com_id) -> float | None:
    """Lo que ganó hoy en la lotería de esa comunidad (None si aún no la jugó o no se sabe)."""
    guardado = db.ajuste(CLAVE_LOTERIA + str(com_id)) or ""
    dia, _, valor = guardado.partition(":")
    if dia != tiempo.hoy().isoformat() or not valor:
        return None
    return float(valor)


def registrar_estado_loteria(db, com_id, estado: str) -> None:
    db.guardar_ajuste(CLAVE_ESTADO_LOTERIA + str(com_id), f"{tiempo.hoy().isoformat()}:{estado}")


def estado_loteria_de_hoy(db, com_id) -> str | None:
    guardado = db.ajuste(CLAVE_ESTADO_LOTERIA + str(com_id)) or ""
    dia, _, estado = guardado.partition(":")
    if dia != tiempo.hoy().isoformat() or not estado:
        return None
    return estado


def total_monedas(monedero: dict) -> float | None:
    """Las monedas del monedero (con decimales si AltAmino los da)."""
    for clave in ("totalCoinsFloat", "totalCoins"):
        if isinstance(monedero.get(clave), (int, float)):
            return float(monedero[clave])
    return None
