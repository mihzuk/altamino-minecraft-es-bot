"""Paradas de mantenimiento: !mantenimiento avisa en los chats de Bigotes, pone un aviso en su
biografía y lo apaga; al volver a encender, avisa de que ha vuelto y deja la biografía como estaba.

Lo necesario para volver (en qué chats avisó y la biografía original) se guarda en la base de
datos antes de tocar nada, así funciona aunque el ordenador se apague a mitad.
La librería no trae funciones para la biografía ni para la lista de chats, así que se piden
directamente al servidor.
"""

import asyncio
import json
import logging
import time

from bot import estilo, textos

log = logging.getLogger("bot")

#clave de ajustes (una por comunidad) donde se guarda que Bigotes se fue a mantenimiento
CLAVE = "mantenimiento:"
#tipos de chat donde se avisa: 1 de grupo, 2 público (en los privados, no)
TIPOS_CON_AVISO = (1, 2)
#pausa entre un aviso y el siguiente, para no saturar AltAmino
PAUSA_ENTRE_AVISOS = 1.0
#segundos entre el último aviso y el apagado
ESPERA_APAGADO = 3


async def _json(sub_client, metodo: str, ruta: str, datos: dict | None = None) -> dict:
    return await (await sub_client.req.make_async_request(metodo, ruta, datos)).json()


async def chats_del_bot(sub_client, com_id) -> list[str]:
    """Los chats de grupo y públicos donde está Bigotes en esa comunidad."""
    datos = await _json(sub_client, "GET", f"/x{com_id}/s/chat/thread?type=joined-me&start=0&size=100")
    return [c["threadId"] for c in datos.get("threadList", [])
            if c.get("threadId") and c.get("type") in TIPOS_CON_AVISO]


async def leer_biografia(sub_client, com_id, user_id: str) -> str:
    datos = await _json(sub_client, "GET", f"/x{com_id}/s/user-profile/{user_id}")
    return (datos.get("userProfile") or {}).get("content") or ""


async def poner_biografia(sub_client, com_id, user_id: str, texto: str) -> None:
    await _json(sub_client, "POST", f"/x{com_id}/s/user-profile/{user_id}",
                {"content": texto, "timestamp": int(time.time() * 1000)})


async def avisar(enviar, chats: list[str], texto: str) -> None:
    """Manda el mismo aviso a varios chats, con una pausa entre uno y otro."""
    for i, chat_id in enumerate(chats):
        if i:
            await asyncio.sleep(PAUSA_ENTRE_AVISOS)
        try:
            await enviar(chat_id, texto)
        except Exception as error:
            log.warning("No pude avisar en el chat %s: %s", chat_id, error)


async def irse(db, sub_client, com_id, bot_id: str, motivo: str, enviar) -> list[str]:
    """Todo lo de !mantenimiento menos apagar. Devuelve los chats donde avisó."""
    chats = await chats_del_bot(sub_client, com_id)
    biografia = await leer_biografia(sub_client, com_id, bot_id)
    #primero se apunta todo, por si algo falla después
    db.guardar_ajuste(CLAVE + str(com_id), json.dumps(
        {"chats": chats, "biografia": biografia, "motivo": motivo}, ensure_ascii=False))
    try:
        await poner_biografia(sub_client, com_id, bot_id,
                              textos.BIOGRAFIA_MANTENIMIENTO.format(motivo=motivo) + biografia)
    except Exception as error:
        log.warning("No pude poner el aviso en la biografía: %s", error)
    await avisar(enviar, chats, textos.mantenimiento(motivo))
    return chats


async def volver(client, db, formato: bool = True) -> None:
    """Al encender: si se fue a mantenimiento, deja la biografía como estaba y avisa."""
    for clave, valor in db.ajustes_que_empiezan(CLAVE).items():
        com_id = clave.removeprefix(CLAVE)
        try:
            guardado = json.loads(valor)
        except ValueError:
            guardado = {}
        sub_client = client.get_community_client(int(com_id))
        try:
            await poner_biografia(sub_client, com_id, client.userId, guardado.get("biografia") or "")
        except Exception as error:
            log.warning("No pude dejar la biografía como estaba: %s", error)
        texto = textos.VUELTA_MANTENIMIENTO
        if not formato:
            texto = estilo.quitar_formato(texto)

        async def enviar(chat_id, mensaje, sub_client=sub_client):
            await sub_client.send_message(chat_id, mensaje)

        await avisar(enviar, guardado.get("chats") or [], texto)
        #se borra al final: si algo falla antes, se vuelve a intentar en el siguiente arranque
        db.guardar_ajuste(clave, None)
        log.info("De vuelta del mantenimiento en la comunidad %s", com_id)
