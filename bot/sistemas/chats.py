"""Los chats donde está Bigotes: cuáles llevan tiempo parados, para que el staff le saque de
ellos con !chats limpiar si se llena el máximo.

Solo se tocan los públicos y los de grupo (los privados no cuentan para el máximo). Nunca se sale
del chat donde se escribe el comando ni de los que tienen algo programado con "aquí" (novedades,
resumen, dato del día, reto, jefes, sugerencias...): esos se guardan en los ajustes.
"""

from bot.amino import api
from bot.nucleo.tiempo import leer_fecha_iso

TIPOS = (api.CHAT_GRUPO, api.CHAT_PUBLICO)
#días sin mensajes por defecto, y el mínimo que se deja pedir
DIAS_POR_DEFECTO = 30
DIAS_MINIMO = 7
DIA = 86400


def dias_parado(chat: dict, ahora: float) -> float | None:
    """Días desde el último mensaje del chat, o None si AltAmino no lo dice."""
    momento = leer_fecha_iso(chat.get("latestActivityTime"))
    if momento is None:
        momento = leer_fecha_iso((chat.get("lastMessageSummary") or {}).get("createdTime"))
    return None if momento is None else max(0.0, (ahora - momento) / DIA)


def protegidos(db, chat_actual: str | None) -> set[str]:
    """Chats de los que no se sale: el actual y los que tienen algo programado."""
    guardados = {v for v in db.ajustes_que_empiezan("").values() if v}
    return guardados | ({chat_actual} if chat_actual else set())


def parados(chats: list[dict], ahora: float) -> list[tuple[dict, float]]:
    """Los públicos y de grupo con fecha conocida, del más parado al menos."""
    con_dias = [(c, dias_parado(c, ahora)) for c in chats if c.get("type") in TIPOS]
    return sorted(((c, d) for c, d in con_dias if d is not None), key=lambda x: -x[1])


def para_limpiar(chats: list[dict], ahora: float, dias: float, no_tocar: set[str]) -> list[dict]:
    """Los chats de los que salir: parados al menos esos días y que no estén protegidos."""
    return [c for c, d in parados(chats, ahora) if d >= dias and c["threadId"] not in no_tocar]
