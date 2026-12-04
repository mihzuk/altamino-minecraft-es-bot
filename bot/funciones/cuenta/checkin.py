"""El check-in diario de Bigotes en sus comunidades, como cualquier miembro: así suma días
seguidos y sube de nivel en AltAmino. Después juega la lotería del check-in (las tarjetas de
monedas), también una vez al día, como haría una persona al tocarla en la app.

Se intenta una vez al día por comunidad (lo hace el vigilante). Vaya bien o mal, el día queda
apuntado: si AltAmino no lo acepta, no se insiste hasta el día siguiente. El staff puede hacerlo
a mano con !check-in: hace lo que falte de hoy (o lo reintenta si falló).
"""

import logging
from dataclasses import dataclass

from bot.amino import api
from bot.nucleo import tiempo

log = logging.getLogger("bot")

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


@dataclass(frozen=True)
class Hecho:
    """Cómo acabó el check-in de hoy: estado es uno de los de arriba (LOTERIA_JUGADA si todo fue
    bien); ya es True si no hizo falta hacer nada; error, lo que dijo AltAmino si falló."""

    estado: str
    ya: bool = False
    dias: int | None = None
    monedas: float | None = None
    error: str | None = None


def _mensaje(respuesta: dict) -> str:
    return _error((respuesta or {}).get("api:message") or (respuesta or {}).get("api:statuscode"))


def _error(error) -> str:
    #sin el punto final: el texto de Bigotes sigue detrás
    return str(error).strip().rstrip(".")


def ya_hecho(db, com_id) -> bool:
    """Si hoy ya hizo el check-in y jugó la lotería en esa comunidad."""
    estado = estado_loteria_de_hoy(db, com_id)
    return estado == LOTERIA_JUGADA or (estado is None and loteria_de_hoy(db, com_id) is not None)


async def hacer(db, sub_client, com_id) -> Hecho:
    """El check-in de hoy y su lotería en una comunidad, lo que falte: si el check-in ya salió
    y falló la lotería, solo la lotería. Apunta el día y cada paso (los mira !monedas)."""
    if ya_hecho(db, com_id):
        return Hecho(LOTERIA_JUGADA, ya=True, monedas=loteria_de_hoy(db, com_id))
    dias = None
    if estado_loteria_de_hoy(db, com_id) not in (LOTERIA_PENDIENTE, LOTERIA_FALLIDA):
        apuntar(db, com_id)
        registrar_estado_loteria(db, com_id, CHECKIN_PENDIENTE)
        try:
            respuesta = await api.check_in(sub_client, com_id, minutos_zona())
        except Exception as error:
            if not api.ya_hecho_hoy(error):
                registrar_estado_loteria(db, com_id, CHECKIN_FALLIDO)
                log.warning("No pude hacer el check-in en %s: %s", com_id, error)
                return Hecho(CHECKIN_FALLIDO, error=_error(error))
            #ya estaba hecho (desde la app, por ejemplo): queda la lotería
            respuesta = {}
        bien, dias = resultado(respuesta)
        if not bien:
            registrar_estado_loteria(db, com_id, CHECKIN_FALLIDO)
            log.warning("AltAmino no aceptó el check-in en %s: %s", com_id, _mensaje(respuesta))
            return Hecho(CHECKIN_FALLIDO, error=_mensaje(respuesta))
        log.info("Check-in hecho en la comunidad %s%s", com_id,
                 f" ({dias} {'día seguido' if dias == 1 else 'días seguidos'})" if dias else "")
    #después, las tarjetas de la lotería del check-in
    registrar_estado_loteria(db, com_id, LOTERIA_PENDIENTE)
    try:
        respuesta = await api.loteria(sub_client, com_id, minutos_zona())
    except Exception as error:
        if api.ya_hecho_hoy(error):
            apuntar_loteria(db, com_id, None)
            return Hecho(LOTERIA_JUGADA, ya=True)
        registrar_estado_loteria(db, com_id, LOTERIA_FALLIDA)
        log.warning("No pude jugar la lotería del check-in en %s: %s", com_id, error)
        return Hecho(LOTERIA_FALLIDA, dias=dias, error=_error(error))
    bien, monedas = premio_loteria(respuesta)
    if not bien:
        registrar_estado_loteria(db, com_id, LOTERIA_FALLIDA)
        log.warning("AltAmino no aceptó la lotería del check-in en %s: %s", com_id, _mensaje(respuesta))
        return Hecho(LOTERIA_FALLIDA, dias=dias, error=_mensaje(respuesta))
    apuntar_loteria(db, com_id, monedas)
    log.info("Lotería del check-in en %s: %s", com_id, f"+{monedas:g} monedas" if monedas else "sin premio esta vez")
    return Hecho(LOTERIA_JUGADA, dias=dias, monedas=monedas)
