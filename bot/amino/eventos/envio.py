"""Todo lo que escribe Bigotes: formato, mensajes largos partidos, imágenes, privados y el "escribiendo..."."""

import asyncio
import logging
import time

from bot import comandos, textos
from bot.amino import api, fotos
from bot.amino.eventos import constantes as c
from bot.amino.eventos.estado import Estado
from bot.dibujo import estilo
from bot.nucleo import prefijos, temas

log = logging.getLogger("bot")


class Envio(Estado):
    """Todo lo que escribe Bigotes: formato, mensajes largos partidos, imágenes, privados y el "escribiendo...". Es una parte de Bigotes (bot/amino/eventos/bigotes.py)."""

    def dar_formato(self, texto: str, destacando: bool = True, com_id=None) -> str:
        """Todo lo que escribe Bigotes pasa por aquí: centrado, compacto y con lo importante
        destacado, o sin códigos si esa comunidad lo apagó con !config formato no. Antes, la
        moneda y las palabras del tema de esa comunidad (esmeraldas -> anillos en Sonic)."""
        ajustes = self.ajustes.de(com_id)
        texto = temas.de(ajustes).adaptar(texto)
        texto = estilo.vestir(texto, destacando) if ajustes.si("formato") else estilo.quitar_formato(texto)
        #y los comandos con el prefijo de la comunidad (!config prefijo): «.ayuda» en vez de «!ayuda»
        return prefijos.a_la_comunidad(texto, ajustes.valor("prefijo"))

    async def escribiendo(self, com_id, chat_id: str) -> None:
        """Que en el chat se vea "Bigotes está escribiendo..." mientras prepara algo que tarda.
        Se quita al enviar la respuesta (AltAmino no lo quita solo), o a los
        MAXIMO_ESCRIBIENDO segundos si no llega a contestar. Es solo un detalle: si falla, no
        pasa nada."""
        try:
            await self.client.typing(chat_id, int(com_id))
        except Exception as error:
            log.debug("No pude ponerme a escribir en %s: %s", chat_id, error)
            return
        momento = time.time()
        self.escribiendo_en[chat_id] = (int(com_id), momento)

        async def parar_si_sigue():
            await asyncio.sleep(c.MAXIMO_ESCRIBIENDO)
            if self.escribiendo_en.get(chat_id, (0, None))[1] == momento:
                await self.dejar_de_escribir(chat_id)

        asyncio.create_task(parar_si_sigue())

    async def dejar_de_escribir(self, chat_id: str) -> None:
        """Quita el "escribiendo..." de ese chat, si Bigotes lo había puesto. La librería solo
        sabe empezar; para terminar se manda el aviso de fin (306) por el websocket."""
        if chat_id not in self.escribiendo_en:
            return
        com_id, _ = self.escribiendo_en.pop(chat_id)
        datos = {
            "actions": ["Typing"],
            "threadId": chat_id,
            "target": f"ndc://x{com_id}/chat-thread/{chat_id}",
            "params": {"threadType": 2},
            "ndcId": com_id,
            "id": str(int(time.time() * 1000)),
        }
        try:
            await self.client.ws_send(req_t=c.FIN_ESCRIBIENDO, o=datos)
        except Exception as error:
            log.debug("No pude dejar de escribir en %s: %s", chat_id, error)

    def etiquetar(self, texto: str, menciones: list[str] | None,
                  autor: tuple[str, str | None] | None) -> tuple[str, list[str] | None]:
        """Si el mensaje nombra a quien se contesta (autor: su ID y su nick) al principio, su
        nombre pasa a ser una mención de verdad: sale como etiqueta y le llega el aviso.

        Si el mensaje ya etiqueta a otra persona ("Steve le da 10 esmeraldas a @Alex"), el autor
        no se etiqueta además: el aviso es para la otra persona, no para quien escribió."""
        if autor is None or menciones:
            return texto, menciones
        user_id, nick = autor
        if not user_id or user_id == self.client.userId:
            return texto, menciones
        etiquetado = estilo.etiquetar(texto, textos.nombre(nick))
        if etiquetado is None:
            return texto, menciones
        return etiquetado, [*(menciones or []), user_id]

    async def enviar(self, sub_client, chat_id: str, texto: str, destacando: bool = True,
                     autor: tuple[str, str | None] | None = None, **opciones) -> list[str]:
        """Todos los mensajes salen por aquí, así el formato se puede apagar en un solo sitio. Si
        no cabe en la pantalla del móvil, se manda en varios mensajes (por secciones): la cita
        va en el primero y cada mención en el trozo donde sale su nombre. Con autor, su nombre
        se etiqueta de verdad (ver etiquetar). Devuelve los IDs de los mensajes que mandó."""
        texto, menciones = self.etiquetar(texto, opciones.pop("mentionUserIds", None), autor)
        com_id = sub_client.comId
        trozos = estilo.partir(self.dar_formato(texto, destacando, com_id),
                               int(self.ajustes.de(com_id).numero("lineas-mensaje")))
        enviados = []
        try:
            for i, trozo in enumerate(trozos):
                if i:
                    opciones.pop("replyId", None)
                    await asyncio.sleep(c.PAUSA_TROZOS)
                suyas = menciones if len(trozos) == 1 or (menciones and estilo.INICIO_MENCION in trozo) else None
                message_id = api.id_de_mensaje(
                    await sub_client.send_message(chat_id, trozo, mentionUserIds=suyas, **opciones))
                if message_id:
                    enviados.append(message_id)
        finally:
            await self.dejar_de_escribir(chat_id)
        return enviados

    async def enviar_imagen(self, sub_client, chat_id: str, texto: str, imagen: bytes,
                            reply_id: str | None = None, menciones: list[str] | None = None,
                            autor: tuple[str, str | None] | None = None) -> None:
        """Imagen y texto en un mismo mensaje (si el texto es largo, lo que no cabe va detrás)."""
        texto, menciones = self.etiquetar(texto, menciones, autor)
        com_id = sub_client.comId
        trozos = estilo.partir(self.dar_formato(texto, com_id=com_id),
                               int(self.ajustes.de(com_id).numero("lineas-mensaje")))
        try:
            await api.enviar_imagen(sub_client, sub_client.comId, chat_id, trozos[0], imagen, reply_id, menciones)
            for trozo in trozos[1:]:
                await asyncio.sleep(c.PAUSA_TROZOS)
                await sub_client.send_message(chat_id, trozo)
        finally:
            await self.dejar_de_escribir(chat_id)

    async def contestar(self, sub_client, chat_id: str, respuesta, reply_id: str | None = None,
                        autor: tuple[str, str | None] | None = None) -> None:
        """Manda una respuesta de un comando o de un juego: texto, texto con menciones, o una
        imagen con su texto (si la imagen no se puede enviar, va el texto completo) o una nota de
        voz (si no se puede enviar, va su texto de respaldo). Después,
        los mensajes privados que lleve (por ejemplo, las fichas del dominó)."""
        if not isinstance(respuesta, comandos.Respuesta):
            await self.enviar(sub_client, chat_id, respuesta, autor=autor, replyId=reply_id)
            return
        enviada = False
        if respuesta.audio:
            try:
                await api.enviar_nota_de_voz(sub_client, sub_client.comId, chat_id, respuesta.audio, reply_id)
                enviada = True
            except Exception as error:
                log.warning("No pude enviar la nota de voz, mando el texto: %s", error)
        elif respuesta.imagen:
            try:
                await self.enviar_imagen(sub_client, chat_id, respuesta.texto, respuesta.imagen, reply_id,
                                         respuesta.menciones or None, autor)
                enviada = True
            except Exception as error:
                log.warning("No pude enviar la imagen, mando el texto: %s", error)
        if not enviada:
            #si la imagen o la nota de voz fallaron, va el texto completo (respaldo)
            con_adjunto = respuesta.imagen or respuesta.audio
            texto = (respuesta.respaldo or respuesta.texto) if con_adjunto else respuesta.texto
            await self.enviar(sub_client, chat_id, texto, autor=autor, replyId=reply_id,
                              mentionUserIds=respuesta.menciones or None)
        for user_id, texto in respuesta.privados.items():
            try:
                await self.enviar_privado(sub_client, user_id, texto)
            except Exception as error:
                log.warning("No pude mandar un mensaje privado a %s: %s", user_id, error)

    async def enviar_privado(self, sub_client, user_id: str, texto: str) -> None:
        """Un mensaje privado. El chat privado con cada persona se abre una vez y se recuerda; si ya
        no sirve (porque esa persona lo dejó), se abre otro."""
        com_id = str(sub_client.comId)
        clave = f"privado:{com_id}:{user_id}"
        texto = self.dar_formato(texto, com_id=com_id)
        chat_privado = self.db.ajuste(clave)
        if chat_privado:
            try:
                await sub_client.send_message(chat_privado, texto)
                return
            except Exception:
                self.db.guardar_ajuste(clave, None)
        chat_privado = await api.abrir_chat_privado(sub_client, com_id, user_id, texto)
        if chat_privado:
            self.db.guardar_ajuste(clave, chat_privado)

    async def consultar_perfil(self, sub_client, user_id: str):
        """El perfil de AltAmino de un miembro, o None si no se pudo consultar."""
        try:
            return await sub_client.get_user_info(user_id)
        except Exception as error:
            log.warning("No pude ver el perfil de %s: %s", user_id, error)
            return None

    async def precargar_foto_bot(self, sub_client, com_id) -> None:
        """Deja lista la foto de Bigotes (solo pregunta a AltAmino si no la tiene de hace menos
        de una hora)."""
        try:
            fotos.precargar(await self.foto_del_bot(sub_client, com_id))
        except Exception as error:
            log.warning("No pude preparar la foto de Bigotes: %s", error)

    async def foto_del_bot(self, sub_client, com_id) -> str | None:
        """El enlace de la foto que tiene Bigotes en su perfil. Se mira como mucho una vez por hora,
        así si le cambias la foto en la app, las tarjetas la cogen sola."""
        guardada = self.fotos_bot.get(str(com_id))
        if guardada and time.time() - guardada[1] < 3600:
            return guardada[0]
        if not self.client.userId:  #sin sesión todavía
            return None
        perfil = await self.consultar_perfil(sub_client, self.client.userId)
        enlace = getattr(perfil, "icon", None)
        self.fotos_bot[str(com_id)] = (enlace, time.time())
        return enlace
