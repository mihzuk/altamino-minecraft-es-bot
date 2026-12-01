"""Los chats donde está Bigotes: la lista numerada de !chats (para sacarle de uno con
!chats salir 3) y cuáles llevan tiempo parados (!chats limpiar 30).

En AltAmino hay tres tipos de chat: privado de dos (0), privado de grupo (1, solo se entra por
invitación) y público (2). Los dos primeros son privados: no cuentan para el máximo y
!chats limpiar no los toca. Tampoco sale nunca del chat donde se escribe el comando ni de los
que tienen algo programado con "aquí" (novedades, resumen, dato del día, reto, jefes,
sugerencias...): esos se guardan en los ajustes.
"""

import json

from bot.amino import api
from bot.nucleo.tiempo import leer_fecha_iso

#los que salen numerados en !chats (los privados de dos solo se cuentan)
TIPOS_LISTA = (api.CHAT_PUBLICO, api.CHAT_GRUPO)
#los privados: de dos (0) y de grupo (1), para !chats salir privados
TIPOS_PRIVADOS = (api.CHAT_PRIVADO, api.CHAT_GRUPO)
#los que se pueden limpiar por estar parados
TIPOS_LIMPIAR = (api.CHAT_PUBLICO,)
#días sin mensajes por defecto, y el mínimo que se deja pedir
DIAS_POR_DEFECTO = 30
DIAS_MINIMO = 7
DIA = 86400
#chats por página en !chats
POR_PAGINA = 25
#la última lista que se enseñó en cada comunidad, para que !chats salir 3 sea ese mismo chat
CLAVE_LISTA = "chats_lista:"


def nombre(chat: dict, bot_id: str | None = None) -> str:
    """El título del chat; si no tiene (pasa en los grupos), quiénes están."""
    if chat.get("title"):
        return chat["title"]
    nicks = [m.get("nickname") for m in chat.get("membersSummary") or []
             if m.get("nickname") and m.get("uid") != bot_id]
    if not nicks:
        return "Sin nombre"
    if len(nicks) > 3:
        return f"Con {', '.join(nicks[:3])} y más"
    return "Con " + (" y ".join(nicks) if len(nicks) < 3 else f"{nicks[0]}, {nicks[1]} y {nicks[2]}")


def dias_parado(chat: dict, ahora: float) -> float | None:
    """Días desde el último mensaje del chat, o None si AltAmino no lo dice."""
    momento = leer_fecha_iso(chat.get("latestActivityTime"))
    if momento is None:
        momento = leer_fecha_iso((chat.get("lastMessageSummary") or {}).get("createdTime"))
    return None if momento is None else max(0.0, (ahora - momento) / DIA)


def listado(chats: list[dict], bot_id: str | None = None) -> list[dict]:
    """Los públicos y después los grupos privados, cada parte por nombre: el orden de !chats."""
    def orden(chat):
        return (chat.get("type") != api.CHAT_PUBLICO, nombre(chat, bot_id).lower(), chat["threadId"])
    return sorted((c for c in chats if c.get("type") in TIPOS_LISTA), key=orden)


def guardar_lista(db, com_id, chats: list[dict]) -> None:
    db.guardar_ajuste(CLAVE_LISTA + str(com_id), json.dumps([c["threadId"] for c in chats]))


def de_la_lista(db, com_id, numeros: list[int]) -> list[str] | None:
    """Los IDs de esos números de la última lista de !chats (None si no se ha pedido nunca).
    Los números que no están se ignoran."""
    guardada = db.ajuste(CLAVE_LISTA + str(com_id))
    if not guardada:
        return None
    ids = json.loads(guardada)
    return [ids[n - 1] for n in numeros if 1 <= n <= len(ids)]


def protegidos(db, chat_actual: str | None) -> set[str]:
    """Chats de los que no se sale al limpiar: el actual y los que tienen algo programado."""
    guardados = {v for v in db.ajustes_que_empiezan("").values() if v}
    return guardados | ({chat_actual} if chat_actual else set())


def para_limpiar(chats: list[dict], ahora: float, dias: float, no_tocar: set[str]) -> list[dict]:
    """Los públicos parados al menos esos días y que no estén protegidos (los que no dicen
    cuándo fue su último mensaje, tampoco)."""
    salir = []
    for chat in chats:
        parado = dias_parado(chat, ahora)
        if (chat.get("type") in TIPOS_LIMPIAR and parado is not None and parado >= dias
                and chat["threadId"] not in no_tocar):
            salir.append(chat)
    return salir


def privados_para_salir(db, com_id, chats: list[dict], chat_actual: str | None,
                        jugando: set[str]) -> list[dict]:
    """Los privados (de dos y de grupo) de los que salir con !chats salir privados: todos menos
    el chat donde se escribe y los de quien está en una partida que le manda sus fichas o cartas
    por privado (el chat que Bigotes abrió para eso, o cualquier privado donde esté)."""
    de_partidas = {db.ajuste(f"privado:{com_id}:{uid}") for uid in jugando} - {None}
    salir = []
    for chat in chats:
        if chat.get("type") not in TIPOS_PRIVADOS or chat["threadId"] in de_partidas | {chat_actual}:
            continue
        miembros = {m.get("uid") for m in chat.get("membersSummary") or []}
        if miembros & jugando:
            continue
        salir.append(chat)
    return salir
