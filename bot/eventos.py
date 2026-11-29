"""Manejadores de eventos del websocket de AltAmino."""

import logging

from altamino.objects.args import wsEvent

from bot import comandos, textos
from bot.antispam import Limitador
from bot.config import Config

log = logging.getLogger("bot")

#tiempo mínimo entre dos bienvenidas a la misma persona en el mismo chat (por si entra y sale)
ESPERA_BIENVENIDA = 300


def registrar(client, config: Config) -> None:
    """Registra los manejadores de eventos en el cliente."""
    limite_comandos = Limitador(config.espera_comandos)
    limite_bienvenidas = Limitador(ESPERA_BIENVENIDA)

    def debe_ignorar(event) -> bool:
        #ignoro mis propios mensajes (para no responderme en bucle), los de otras comunidades
        #y los eventos que no tienen comunidad
        if event.message.author.userId == client.userId:
            return True
        if config.comunidad_id and str(event.comId) != str(config.comunidad_id):
            return True
        return event.sub_client is None

    @client.event(wsEvent.on_text_message)
    async def al_recibir_mensaje(event):
        if debe_ignorar(event):
            return
        respuesta = comandos.responder(event.message.content)
        if not respuesta:
            return
        #anti-spam: si el usuario acaba de usar un comando en este chat, no le contesto
        if not limite_comandos.permitir(event.message.chatId, event.message.author.userId):
            return
        await event.sub_client.send_message(
            event.message.chatId, respuesta, replyId=event.message.messageId
        )

    @client.event(wsEvent.on_group_member_join)
    async def al_entrar_alguien(event):
        if debe_ignorar(event):
            return
        if not limite_bienvenidas.permitir(event.message.chatId, event.message.author.userId):
            return
        nombre = event.message.author.nickname or textos.NOMBRE_POR_DEFECTO
        await event.sub_client.send_message(
            event.message.chatId, textos.BIENVENIDA.format(nombre=nombre)
        )

    @client.error_handler()
    async def al_fallar(error, event):
        log.error("%s: %s", type(error).__name__, error)
