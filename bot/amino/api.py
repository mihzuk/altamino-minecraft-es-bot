"""Todo lo que Bigotes le pide al servidor de AltAmino, en un solo sitio.

Casi todo usa la librería altamino.py (el fork mihzuk/altamino.py, que trae los arreglos y las
funciones que faltaban). Aquí se adapta a lo que espera el resto del bot: nombres en español,
el ID de la comunidad explícito y diccionarios en vez de los objetos de la librería (de cada
objeto se usa .data, la respuesta tal cual).

Unas pocas peticiones siguen a mano, cada una con su motivo. Si AltAmino cambia una ruta, solo
hay que tocar aquí (o en la librería).
Todas reciben el cliente de la comunidad (sub_client) y el ID de la comunidad.
"""

import time

#tipos de chat de AltAmino
CHAT_PRIVADO = 0
CHAT_GRUPO = 1
CHAT_PUBLICO = 2
#como mucho tantas páginas de 100 al pedir los chats del bot (los privados también cuentan)
PAGINAS_CHATS = 10


async def _pedir(sub_client, metodo: str, ruta: str, datos: dict | None = None) -> dict:
    """Una petición a mano, para lo que la librería no cubre."""
    respuesta = await sub_client.req.make_async_request(metodo, ruta, datos)
    return await respuesta.json()


#miembros

async def miembros(sub_client, com_id, tipo: str, cantidad: int = 25, desde: int = 0) -> list[dict]:
    """Perfiles de la comunidad por tipo: "recent" (los últimos en entrar, del más nuevo al más
    antiguo), "leaders" (líderes) o "curators" (curadores). desde: la posición por la que empezar."""
    return [perfil.data for perfil in await sub_client.get_all_users(tipo, desde, cantidad)]


async def seguir(sub_client, com_id, user_id: str) -> dict:
    """Bigotes empieza a seguir a alguien, como el botón "Seguir" de su perfil. Devuelve la
    respuesta tal cual (api:statuscode 0 si fue bien).

    A mano: así (con JSON) está probado en vivo; el follow() de la librería manda un formulario
    vacío y no lo hemos probado."""
    return await _pedir(sub_client, "POST", f"/x{com_id}/s/user-profile/{user_id}/member",
                        {"timestamp": int(time.time() * 1000)})


#muro y biografía

async def comentar_en_muro(sub_client, com_id, user_id: str, texto: str, responde_a: str | None = None) -> None:
    """Un comentario en el muro de un perfil. Con responde_a (el ID de otro comentario), queda
    colgado de ese comentario como respuesta."""
    await sub_client.comment_on_wall(user_id, texto, responde_a)


async def comentarios_del_muro(sub_client, com_id, user_id: str, cantidad: int = 25) -> list[dict]:
    """Los comentarios del muro de un perfil, del más nuevo al más antiguo.

    A mano: el Comment de la librería no guarda quién escribió cada comentario, y Bigotes lo
    necesita para contestar."""
    datos = await _pedir(sub_client, "GET",
                         f"/x{com_id}/s/user-profile/{user_id}/comment?sort=newest&start=0&size={cantidad}")
    return datos.get("commentList", [])


async def leer_biografia(sub_client, com_id, user_id: str) -> str:
    """La biografía del perfil, tal cual (a mano: la librería no la lee aparte)."""
    datos = await _pedir(sub_client, "GET", f"/x{com_id}/s/user-profile/{user_id}")
    return (datos.get("userProfile") or {}).get("content") or ""


async def poner_biografia(sub_client, com_id, user_id: str, texto: str) -> None:
    await sub_client.edit_bio(texto, user_id)


#estar en línea

async def poner_en_linea(sub_client, com_id, user_id: str, en_linea: bool = True) -> None:
    """El interruptor de "en línea" del perfil de Bigotes (el punto verde), durante un día. La
    presencia en la lista de conectados va aparte, por el websocket (client.online)."""
    await sub_client.set_online_status(en_linea, 86400)


#avisos del staff (invitaciones a curador o líder)

async def avisos_pendientes(sub_client, com_id) -> list[dict]:
    """Los avisos del staff que esperan respuesta de Bigotes ({"noticeId", "type", "title", ...})."""
    return await sub_client.get_notices(1, comId=com_id)


async def aceptar_aviso(sub_client, com_id, notice_id: str) -> dict:
    """Acepta un aviso, como el botón "Aceptar" de la app."""
    return await sub_client.accept_notice(notice_id, comId=com_id)


#check-in diario

async def check_in(sub_client, com_id, minutos_zona: int) -> dict:
    """El check-in del día en la comunidad, como el botón de la app. minutos_zona: la diferencia
    de la hora de la comunidad con la UTC, en minutos (Colombia: -300). Devuelve la respuesta
    tal cual (api:statuscode 0 si fue bien)."""
    return await sub_client.check_in(minutos_zona, comId=com_id)


async def loteria(sub_client, com_id, minutos_zona: int) -> dict:
    """La lotería del check-in (las tarjetas que salen al hacerlo), una vez al día. Devuelve la
    respuesta tal cual (lotteryLog.awardValue: lo ganado)."""
    return await sub_client.play_lottery(minutos_zona, comId=com_id)


#monedas

async def monedero(sub_client) -> dict:
    """El monedero de la cuenta de Bigotes.

    A mano: es global, no de una comunidad, y en la librería está en el cliente general
    (get_wallet_info), no en el de la comunidad que reciben estas funciones."""
    datos = await _pedir(sub_client, "GET", "/g/s/wallet")
    return datos.get("wallet") or {}


#chats

async def chats_del_bot(sub_client, com_id, tipos: tuple[int, ...] | None = None) -> list[dict]:
    """Los chats donde está el bot ({"threadId", "type", "latestActivityTime", ...}). Con tipos,
    solo esos. AltAmino los da de 100 en 100, así que se piden por páginas."""
    chats: list[dict] = []
    vistos: set[str] = set()
    for pagina in range(PAGINAS_CHATS):
        lista = [chat.data for chat in await sub_client.get_my_chats(pagina * 100, 100)]
        for chat in lista:
            if chat.get("threadId") and chat["threadId"] not in vistos:
                vistos.add(chat["threadId"])
                chats.append(chat)
        if len(lista) < 100:
            break
    if tipos is not None:
        chats = [c for c in chats if c.get("type") in tipos]
    return chats


async def abrir_chat_privado(sub_client, com_id, user_id: str, texto: str) -> str | None:
    """Abre un chat privado con alguien, con un primer mensaje. Devuelve el ID del chat."""
    return (await sub_client.start_chat([user_id], texto, CHAT_PRIVADO)).chatId


async def historial(sub_client, com_id, chat_id: str, cantidad: int = 100) -> list[dict]:
    """Los últimos mensajes de un chat, del más nuevo al más antiguo."""
    return [mensaje.data for mensaje in await sub_client.get_chat_messages(chat_id, cantidad)]


async def enviar_imagen(sub_client, com_id, chat_id: str, texto: str, imagen: bytes,
                        reply_id: str | None = None, menciones: list[str] | None = None) -> None:
    """Una imagen JPEG y un texto en el mismo mensaje."""
    await sub_client.send_image(chat_id, imagen, texto, reply_id, menciones)


#moderación (Bigotes tiene que ser curador o líder)

async def borrar_mensaje(sub_client, com_id, chat_id: str, message_id: str, motivo: str) -> dict:
    """Borra el mensaje de cualquiera como staff, con su motivo (queda en el registro de AltAmino)."""
    return await sub_client.delete_message(chat_id, message_id, asStaff=True, reason=motivo)


async def solo_lectura(sub_client, com_id, chat_id: str, activar: bool) -> dict:
    """Pone un chat en solo lectura (nadie más que el staff puede escribir) o lo quita.

    A mano: aún no está probado en vivo, así que no se ha llevado a la librería."""
    accion = "enable" if activar else "disable"
    return await _pedir(sub_client, "POST", f"/x{com_id}/s/chat/thread/{chat_id}/view-only/{accion}",
                        {"timestamp": int(time.time() * 1000)})


#rankings

async def ranking(sub_client, com_id, tipo: int, cantidad: int) -> list[dict]:
    """El ranking nativo de la comunidad (rankingType de AltAmino: 1 día, 2 semana, 3 reputación,
    4 check-in, 5 quiz)."""
    return [perfil.data for perfil in await sub_client.get_leaderboard(tipo, 0, cantidad, comId=com_id)]
