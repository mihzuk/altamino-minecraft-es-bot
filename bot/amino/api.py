"""Peticiones directas al servidor de AltAmino, todas en un solo sitio.

La librería altamino.py no trae funciones para estas cosas (o la que trae falla, como
get_my_chats), así que se piden a mano. Si AltAmino cambia una ruta, solo hay que tocar aquí.
Todas reciben el cliente de la comunidad (sub_client) y el ID de la comunidad.
"""

import base64
import time

#tipos de chat de AltAmino
CHAT_PRIVADO = 0
CHAT_GRUPO = 1
CHAT_PUBLICO = 2
#como mucho tantas páginas de 100 al pedir los chats del bot (los privados también cuentan)
PAGINAS_CHATS = 10


async def _pedir(sub_client, metodo: str, ruta: str, datos: dict | None = None) -> dict:
    respuesta = await sub_client.req.make_async_request(metodo, ruta, datos)
    return await respuesta.json()


#miembros

async def miembros(sub_client, com_id, tipo: str, cantidad: int = 25, desde: int = 0) -> list[dict]:
    """Perfiles de la comunidad por tipo: "recent" (los últimos en entrar, del más nuevo al más
    antiguo), "leaders" (líderes) o "curators" (curadores). desde: la posición por la que empezar."""
    datos = await _pedir(sub_client, "GET", f"/x{com_id}/s/user-profile?type={tipo}&start={desde}&size={cantidad}")
    return datos.get("userProfileList", [])


async def seguir(sub_client, com_id, user_id: str) -> dict:
    """Bigotes empieza a seguir a alguien, como el botón "Seguir" de su perfil. (AltAmino no
    tiene la de seguir a varios de golpe.) Devuelve la respuesta tal cual (api:statuscode 0 si
    fue bien)."""
    return await _pedir(sub_client, "POST", f"/x{com_id}/s/user-profile/{user_id}/member",
                        {"timestamp": int(time.time() * 1000)})


#muro y biografía

async def comentar_en_muro(sub_client, com_id, user_id: str, texto: str, responde_a: str | None = None) -> None:
    """Un comentario en el muro de un perfil. Con responde_a (el ID de otro comentario), queda
    colgado de ese comentario como respuesta."""
    datos = {"content": texto, "mediaList": [], "eventSource": "UserProfileView"}
    if responde_a:
        datos["respondTo"] = responde_a
    await _pedir(sub_client, "POST", f"/x{com_id}/s/user-profile/{user_id}/comment", datos)


async def comentarios_del_muro(sub_client, com_id, user_id: str, cantidad: int = 25) -> list[dict]:
    """Los comentarios del muro de un perfil, del más nuevo al más antiguo."""
    datos = await _pedir(sub_client, "GET",
                         f"/x{com_id}/s/user-profile/{user_id}/comment?sort=newest&start=0&size={cantidad}")
    return datos.get("commentList", [])


async def leer_biografia(sub_client, com_id, user_id: str) -> str:
    datos = await _pedir(sub_client, "GET", f"/x{com_id}/s/user-profile/{user_id}")
    return (datos.get("userProfile") or {}).get("content") or ""


async def poner_biografia(sub_client, com_id, user_id: str, texto: str) -> None:
    await _pedir(sub_client, "POST", f"/x{com_id}/s/user-profile/{user_id}",
                 {"content": texto, "timestamp": int(time.time() * 1000)})


#estar en línea

#valores de onlineStatus: 1 en línea, 2 desconectado
EN_LINEA = 1
DESCONECTADO = 2


async def poner_en_linea(sub_client, com_id, user_id: str, en_linea: bool = True) -> None:
    """El interruptor de "en línea" del perfil (el punto verde), durante un día. Las apps de Amino
    lo hacen con esta petición; la presencia en la lista de conectados va aparte, por el
    websocket (client.online)."""
    await _pedir(sub_client, "POST", f"/x{com_id}/s/user-profile/{user_id}/online-status",
                 {"onlineStatus": EN_LINEA if en_linea else DESCONECTADO, "duration": 86400,
                  "timestamp": int(time.time() * 1000)})


#avisos del staff (invitaciones a curador o líder)

async def avisos_pendientes(sub_client, com_id) -> list[dict]:
    """Los avisos del staff que esperan respuesta de Bigotes ({"noticeId", "type", "title", ...})."""
    datos = await _pedir(sub_client, "GET", f"/x{com_id}/s/notice?type=usersV2&status=1&start=0&size=25")
    return datos.get("noticeList", [])


async def aceptar_aviso(sub_client, com_id, notice_id: str) -> dict:
    """Acepta un aviso, como el botón "Aceptar" de la app. Va sin datos, como formulario vacío
    (con JSON AltAmino contesta "Invalid request")."""
    respuesta = await sub_client.req.make_async_request(
        "POST", f"/x{com_id}/s/notice/{notice_id}/accept",
        headers={"Content-Type": "application/x-www-form-urlencoded"})
    return await respuesta.json()


#check-in diario

async def check_in(sub_client, com_id, minutos_zona: int) -> dict:
    """El check-in del día en la comunidad, como el botón de la app. minutos_zona: la diferencia
    de la hora de la comunidad con la UTC, en minutos (Colombia: -300). Devuelve la respuesta
    tal cual (api:statuscode 0 si fue bien)."""
    return await _pedir(sub_client, "POST", f"/x{com_id}/s/check-in",
                        {"timezone": minutos_zona, "timestamp": int(time.time() * 1000)})


async def loteria(sub_client, com_id, minutos_zona: int) -> dict:
    """La lotería del check-in (las tarjetas que salen al hacerlo), como al tocarla en la app.
    Se juega una vez al día. Devuelve la respuesta tal cual (lotteryLog.awardValue: lo ganado)."""
    return await _pedir(sub_client, "POST", f"/x{com_id}/s/check-in/lottery",
                        {"timezone": minutos_zona, "timestamp": int(time.time() * 1000)})


#monedas

async def monedero(sub_client) -> dict:
    """El monedero de la cuenta de Bigotes (es global, no de una comunidad)."""
    datos = await _pedir(sub_client, "GET", "/g/s/wallet")
    return datos.get("wallet") or {}


#chats

async def chats_del_bot(sub_client, com_id, tipos: tuple[int, ...] | None = None) -> list[dict]:
    """Los chats donde está el bot ({"threadId", "type", "latestActivityTime", ...}). Con tipos,
    solo esos. AltAmino los da de 100 en 100, así que se piden por páginas."""
    chats: list[dict] = []
    for pagina in range(PAGINAS_CHATS):
        datos = await _pedir(sub_client, "GET",
                             f"/x{com_id}/s/chat/thread?type=joined-me&start={pagina * 100}&size=100")
        lista = datos.get("threadList", [])
        chats.extend(c for c in lista if c.get("threadId") and c["threadId"] not in {x["threadId"] for x in chats})
        if len(lista) < 100:
            break
    if tipos is not None:
        chats = [c for c in chats if c.get("type") in tipos]
    return chats


async def abrir_chat_privado(sub_client, com_id, user_id: str, texto: str) -> str | None:
    """Abre un chat privado con alguien, con un primer mensaje. Devuelve el ID del chat."""
    datos = await _pedir(sub_client, "POST", f"/x{com_id}/s/chat/thread", {
        "type": CHAT_PRIVADO, "inviteeUids": [user_id], "title": None, "content": None,
        "initialMessageContent": texto, "timestamp": int(time.time() * 1000)})
    return (datos.get("thread") or {}).get("threadId")


async def historial(sub_client, com_id, chat_id: str, cantidad: int = 100) -> list[dict]:
    """Los últimos mensajes de un chat, del más nuevo al más antiguo."""
    datos = await _pedir(sub_client, "GET",
                         f"/x{com_id}/s/chat/thread/{chat_id}/message?v=2&pagingType=t&size={cantidad}")
    return datos.get("messageList", [])


async def enviar_imagen(sub_client, com_id, chat_id: str, texto: str, imagen: bytes,
                        reply_id: str | None = None, menciones: list[str] | None = None) -> None:
    """Una imagen JPEG y un texto en el mismo mensaje."""
    datos = {
        "type": 0,
        "content": texto,
        "mediaType": 100,
        "mediaUploadValue": base64.b64encode(imagen).decode(),
        "mediaUploadValueContentType": "image/jpeg",
        "attachedObject": None,
    }
    if reply_id:
        datos["replyMessageId"] = reply_id
    if menciones:
        datos["extensions"] = {"mentionedArray": [{"uid": uid} for uid in menciones]}
    await _pedir(sub_client, "POST", f"/x{com_id}/s/chat/thread/{chat_id}/message", datos)


#moderación (Bigotes tiene que ser curador o líder)

#adminOpName de AltAmino para borrar un mensaje como staff
BORRAR_COMO_STAFF = 102


async def borrar_mensaje(sub_client, com_id, chat_id: str, message_id: str, motivo: str) -> dict:
    """Borra el mensaje de cualquiera como staff, con su motivo (queda en el registro de AltAmino).
    Comprobado en vivo el 2026-12-01."""
    return await _pedir(sub_client, "POST", f"/x{com_id}/s/chat/thread/{chat_id}/message/{message_id}/admin",
                        {"adminOpName": BORRAR_COMO_STAFF, "adminOpNote": {"content": motivo},
                         "timestamp": int(time.time() * 1000)})


async def solo_lectura(sub_client, com_id, chat_id: str, activar: bool) -> dict:
    """Pone un chat en solo lectura (nadie más que el staff puede escribir) o lo quita."""
    accion = "enable" if activar else "disable"
    return await _pedir(sub_client, "POST", f"/x{com_id}/s/chat/thread/{chat_id}/view-only/{accion}",
                        {"timestamp": int(time.time() * 1000)})


#rankings

async def ranking(sub_client, com_id, tipo: int, cantidad: int) -> list[dict]:
    """El ranking nativo de la comunidad (rankingType de AltAmino: 1 día, 2 semana, 3 reputación,
    4 check-in, 5 quiz)."""
    datos = await _pedir(sub_client, "GET",
                         f"/x{com_id}/s/community/leaderboard?rankingType={tipo}&start=0&size={cantidad}")
    return datos.get("userProfileList", [])
