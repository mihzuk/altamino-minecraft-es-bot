"""Todo lo que Bigotes le pide al servidor de AltAmino, en un solo sitio.

Todo usa la librería zarpa (mihzuk/zarpa, que nace del fork de altamino.py con los arreglos
y las funciones que faltaban, todas probadas en vivo). Aquí se adapta a lo que espera el resto del bot: nombres en español,
el ID de la comunidad explícito y diccionarios en vez de los objetos de la librería (de cada
objeto se usa .data, la respuesta tal cual).

Si AltAmino cambia algo, se arregla en la librería (o aquí, si es cómo lo usa Bigotes).
Todas reciben el cliente de la comunidad (sub_client) y el ID de la comunidad.
"""

import base64

#tipos de chat de AltAmino
CHAT_PRIVADO = 0
CHAT_GRUPO = 1
CHAT_PUBLICO = 2
#como mucho tantas páginas de 100 al pedir los chats del bot (los privados también cuentan)
PAGINAS_CHATS = 10


#miembros

async def miembros(sub_client, com_id, tipo: str, cantidad: int = 25, desde: int = 0) -> list[dict]:
    """Perfiles de la comunidad por tipo: "recent" (los últimos en entrar, del más nuevo al más
    antiguo), "leaders" (líderes) o "curators" (curadores). desde: la posición por la que empezar."""
    return [perfil.data for perfil in await sub_client.get_all_users(tipo, desde, cantidad)]


async def seguir(sub_client, com_id, user_id: str) -> dict:
    """Bigotes empieza a seguir a alguien, como el botón "Seguir" de su perfil. Devuelve la
    respuesta tal cual (api:statuscode 0 si fue bien)."""
    return await sub_client.follow(user_id)


async def dejar_de_seguir(sub_client, com_id, user_id: str) -> dict:
    """Bigotes deja de seguir a alguien. Devuelve la respuesta tal cual."""
    return await sub_client.unfollow(user_id)


#muro y biografía

async def comentar_en_muro(sub_client, com_id, user_id: str, texto: str, responde_a: str | None = None) -> None:
    """Un comentario en el muro de un perfil. Con responde_a (el ID de otro comentario), queda
    colgado de ese comentario como respuesta."""
    await sub_client.comment_on_wall(user_id, texto, responde_a)


async def comentarios_del_muro(sub_client, com_id, user_id: str, cantidad: int = 25) -> list[dict]:
    """Los comentarios del muro de un perfil, del más nuevo al más antiguo."""
    return [comentario.data for comentario in await sub_client.get_wall_comments(user_id, "newest", 0, cantidad)]


async def leer_biografia(sub_client, com_id, user_id: str) -> str:
    """La biografía del perfil, tal cual."""
    return (await sub_client.get_user_info(user_id)).content or ""


async def poner_biografia(sub_client, com_id, user_id: str, texto: str) -> None:
    await sub_client.edit_bio(texto, user_id)


#estar en línea

async def poner_en_linea(sub_client, com_id, user_id: str, en_linea: bool = True) -> None:
    """El interruptor de "en línea" del perfil de Bigotes (el punto verde), durante un día. La
    presencia en la lista de conectados va aparte, por el websocket (client.online)."""
    await sub_client.set_online_status(en_linea, 86400)


#blogs

async def blogs_recientes(sub_client, com_id, cantidad: int = 25) -> list[dict]:
    """Las últimas publicaciones de la comunidad (blogs y publicaciones rápidas), de la más nueva
    a la más antigua."""
    return [blog.data for blog in await sub_client.get_recent_blogs(cantidad)]


async def leer_blog(sub_client, com_id, blog_id: str) -> dict:
    """Una publicación concreta de la comunidad, tal cual la devuelve AltAmino."""
    return (await sub_client.get_blog_info(blog_id)).data


async def dar_like(sub_client, com_id, blog_id: str) -> dict:
    """Un "me gusta" a una publicación, como el corazón de la app."""
    return await sub_client.like_blog(blog_id)


async def blogs_destacados(sub_client, com_id, cantidad: int = 25) -> list[dict]:
    """Los blogs destacados por el staff (ahí suelen estar las normas)."""
    return [blog.data for blog in await sub_client.get_featured_blogs(cantidad)]


async def publicar_blog(sub_client, com_id, titulo: str, texto: str) -> str | None:
    """Publica un blog de texto y devuelve su ID (None si AltAmino no lo devuelve)."""
    respuesta = await sub_client.post_blog(titulo, texto)
    return (respuesta.get("blog") or {}).get("blogId")


async def subir_imagen(sub_client, com_id, imagen: bytes, tipo: str = "image/jpeg") -> str | None:
    """Sube una imagen a los servidores de AltAmino y devuelve su enlace (None si no lo da).

    Va directo a la petición: upload_media de la librería solo acepta archivos abiertos, no
    bytes. PENDIENTE de probar en vivo y de pasar al fork."""
    respuesta = await (await sub_client.req.make_async_request(
        "POST", "/g/s/media/upload", imagen, headers={"Content-Type": tipo})).json()
    return respuesta.get("mediaValue")


async def publicar_blog_con_imagenes(sub_client, com_id, titulo: str, texto: str,
                                     imagenes: list[str]) -> str | None:
    """Publica un blog con imágenes y devuelve su ID. imagenes: los enlaces, en orden; como en la
    app, van arriba del blog y la primera es la que se ve en el feed.

    post_blog de la librería no manda imágenes (mediaList). PENDIENTE de probar en vivo y de pasar
    al fork."""
    datos = {
        "title": titulo,
        "content": texto,
        "mediaList": [[100, enlace, None] for enlace in imagenes],
        "type": 0,
    }
    respuesta = await (await sub_client.req.make_async_request(
        "POST", f"/x{com_id}/s/blog", datos)).json()
    return (respuesta.get("blog") or {}).get("blogId")


async def editar_blog(sub_client, com_id, blog_id: str, titulo: str, texto: str) -> dict:
    """Cambia el título y el texto de un blog (sin publicar otro)."""
    return await sub_client.edit_blog(blog_id, titulo, texto)


async def blogs_de(sub_client, com_id, user_id: str, cantidad: int = 25) -> list[dict]:
    """Las publicaciones de una persona en la comunidad, de la más nueva a la más antigua, con su
    texto. Comprobado en vivo el 2026-12-03 (blogList, como los recientes)."""
    respuesta = await (await sub_client.req.make_async_request(
        "GET", f"/x{com_id}/s/blog?type=user&q={user_id}&start=0&size={cantidad}")).json()
    return respuesta.get("blogList") or []


async def borrar_blog(sub_client, com_id, blog_id: str) -> dict:
    """Borra un blog de Bigotes, como el botón de la app."""
    return await sub_client.delete_blog(blog_id)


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

async def monedero(cliente) -> dict:
    """El monedero de la cuenta de Bigotes. Es global, no de una comunidad: por eso recibe el
    cliente general, no el de la comunidad."""
    return (await cliente.get_wallet_info()).data.get("wallet") or {}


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


async def chats_recientes(sub_client, com_id, cantidad: int = 25) -> list[dict]:
    """Los chats del bot con actividad más reciente (una sola página), con su latestActivityTime."""
    return [chat.data for chat in await sub_client.get_my_chats(0, cantidad)]


async def abrir_chat_privado(sub_client, com_id, user_id: str, texto: str) -> str | None:
    """Abre un chat privado con alguien, con un primer mensaje. Devuelve el ID del chat."""
    return (await sub_client.start_chat([user_id], texto, CHAT_PRIVADO)).chatId


async def historial(sub_client, com_id, chat_id: str, cantidad: int = 100) -> list[dict]:
    """Los últimos mensajes de un chat, del más nuevo al más antiguo."""
    return [mensaje.data for mensaje in await sub_client.get_chat_messages(chat_id, cantidad)]


async def enviar_nota_de_voz(sub_client, com_id, chat_id: str, audio: bytes,
                            reply_id: str | None = None) -> None:
    """Una nota de voz: audio AAC en ADTS, como el que graba la app (probado en vivo el 2026-12-03).

    Va directo a la petición: send_media de la librería lo intenta, pero está marcado como
    pendiente de arreglar. PENDIENTE de pasar al fork."""
    datos = {
        "type": 2,
        "content": None,
        "attachedObject": None,
        "mediaType": 110,
        "mediaUploadValueContentType": "audio/aac",
        "mediaUploadValue": base64.b64encode(audio).decode(),
        "uid": sub_client.userId,
    }
    if reply_id:
        datos["replyMessageId"] = reply_id
    await sub_client.req.make_async_request("POST", f"/x{com_id}/s/chat/thread/{chat_id}/message", datos)


async def enviar_imagen(sub_client, com_id, chat_id: str, texto: str, imagen: bytes,
                        reply_id: str | None = None, menciones: list[str] | None = None) -> None:
    """Una imagen JPEG y un texto en el mismo mensaje."""
    await sub_client.send_image(chat_id, imagen, texto, reply_id, menciones)


#moderación (Bigotes tiene que ser curador o líder)

async def borrar_mensaje(sub_client, com_id, chat_id: str, message_id: str, motivo: str) -> dict:
    """Borra el mensaje de cualquiera como staff, con su motivo (queda en el registro de AltAmino)."""
    return await sub_client.delete_message(chat_id, message_id, asStaff=True, reason=motivo)


async def borrar_mensaje_propio(sub_client, com_id, chat_id: str, message_id: str) -> dict:
    """Borra un mensaje del propio bot (no hace falta ser staff)."""
    return await sub_client.delete_message(chat_id, message_id)


def id_de_mensaje(respuesta) -> str | None:
    """El ID del mensaje que acaba de mandarse. AltAmino lo da dentro de «message», y el
    resp.Message de la librería lo busca fuera, así que se mira en los dos sitios."""
    datos = getattr(respuesta, "data", None)
    if not isinstance(datos, dict):
        return None
    return (datos.get("message") or {}).get("messageId") or datos.get("messageId")


async def solo_lectura(sub_client, com_id, chat_id: str, activar: bool) -> dict:
    """Pone un chat en solo lectura (nadie más que el anfitrión y los coanfitriones puede
    escribir) o lo quita. Bigotes tiene que ser anfitrión o coanfitrión de ese chat: ser curador
    no basta (probado en vivo el 2026-12-01)."""
    return await sub_client.set_view_only(chat_id, activar)


#rankings

async def ranking(sub_client, com_id, tipo: int, cantidad: int) -> list[dict]:
    """El ranking nativo de la comunidad (rankingType de AltAmino: 1 día, 2 semana, 3 reputación,
    4 check-in, 5 quiz)."""
    return [perfil.data for perfil in await sub_client.get_leaderboard(tipo, 0, cantidad, comId=com_id)]
