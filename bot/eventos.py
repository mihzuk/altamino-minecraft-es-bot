"""Manejadores de eventos del websocket de AltAmino."""

from altamino.objects.args import wsEvent

from bot import comandos, textos
from bot.config import Config


def registrar(client, config: Config) -> None:
    """Registra los manejadores de eventos en el cliente."""

    def debe_ignorar(event) -> bool:
        # Sus propios mensajes (evita responderse en bucle), otras comunidades
        # o eventos sin comunidad asociada.
        if event.message.author.userId == client.userId:
            return True
        if config.comunidad_id and str(event.comId) != str(config.comunidad_id):
            return True
        return event.sub_client is None

    @client.event(wsEvent.on_text_message)
    async def al_recibir_mensaje(event):
        if debe_ignorar(event):
            return
        respuesta = comandos.responder(event.message.content, config.prefijo)
        if respuesta:
            await event.sub_client.send_message(
                event.message.chatId, respuesta, replyId=event.message.messageId
            )

    @client.event(wsEvent.on_group_member_join)
    async def al_entrar_alguien(event):
        if debe_ignorar(event):
            return
        nombre = event.message.author.nickname or textos.NOMBRE_POR_DEFECTO
        await event.sub_client.send_message(
            event.message.chatId, textos.BIENVENIDA.format(nombre=nombre)
        )

    @client.error_handler()
    async def al_fallar(error, event):
        print(f"[error] {type(error).__name__}: {error}")
