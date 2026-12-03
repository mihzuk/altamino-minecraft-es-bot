"""El automod, el anti-raid y el registro de mensajes borrados (!botlog)."""

import asyncio
import logging
import time

from bot import textos
from bot.amino import api
from bot.amino.eventos import constantes as c
from bot.amino.eventos.envio import Envio
from bot.funciones.moderacion import botlog
from bot.funciones.moderacion import moderacion as moderacion_mod
from bot.nucleo import tiempo

log = logging.getLogger("bot")


class Moderacion(Envio):
    """El automod, el anti-raid y !botlog. Es una parte de Bigotes (bot/amino/eventos/bigotes.py)."""

    def guardar_en_botlog(self, com_id, msg, autor) -> None:
        """Con !botlog encendido, cada mensaje con texto se guarda unas horas por si lo borran."""
        if self.ajustes.de(com_id).si("botlog"):
            botlog.guardar(self.db, com_id, msg.chatId, msg.messageId, autor.userId,
                           textos.nombre(autor.nickname), msg.content, self.db.ahora())

    async def revisar_botlog(self) -> None:
        """Cada pocos minutos, en las comunidades con !botlog: borra lo caducado, mira el historial
        de los chats con mensajes guardados y avisa en el registro de los borrados. Con !botlog
        apagado, se asegura de que no quede nada guardado."""
        ahora = time.time()
        for com_id in list(self.comunidades):
            ajustes = self.ajustes.de(com_id)
            if not ajustes.si("botlog"):
                if com_id not in self.botlog_vacio:
                    botlog.borrar_todo(self.db, com_id)
                    self.botlog_vacio.add(com_id)
                continue
            self.botlog_vacio.discard(com_id)
            if ahora - self.ultima_revision_botlog.get(com_id, 0) < c.INTERVALO_BOTLOG:
                continue
            self.ultima_revision_botlog[com_id] = ahora
            sub_client = self.client.get_community_client(int(com_id))
            momento = self.db.ahora()
            horas = botlog.horas(ajustes.valor("botlog-horas"))
            botlog.limpiar(self.db, com_id, horas, momento)
            await self.borrar_avisos_caducados(sub_client, com_id, horas, momento)
            await self.buscar_borrados(sub_client, com_id, momento)
            await self.avisar_borrados(sub_client, com_id)

    async def borrar_avisos_caducados(self, sub_client, com_id, horas: int, momento: int) -> None:
        """Los avisos del registro que ya pasaron las horas se borran también del chat. Si no se
        puede (ya no existe, o AltAmino falla), se olvida igual: no se guarda nada para siempre."""
        for chat_id, message_id in botlog.avisos_caducados(self.db, com_id, horas, momento):
            try:
                await api.borrar_mensaje_propio(sub_client, com_id, chat_id, message_id)
            except Exception as error:
                log.debug("Botlog: no pude borrar el aviso %s: %s", message_id, error)
            botlog.olvidar_aviso(self.db, com_id, message_id)

    async def buscar_borrados(self, sub_client, com_id, momento: int) -> None:
        chats = botlog.chats_a_revisar(self.db, com_id)
        if not chats:
            return
        try:
            vigilados = {chat["threadId"] for chat in await api.chats_del_bot(sub_client, com_id, botlog.TIPOS_CHAT)}
        except Exception as error:
            log.warning("Botlog: no pude ver mis chats en %s: %s", com_id, error)
            return
        #lo de los chats privados (o de los que ya no estoy) no se guarda
        botlog.olvidar_chats(self.db, com_id, [chat_id for chat_id in chats if chat_id not in vigilados])
        for chat_id in chats:
            if chat_id not in vigilados:
                continue
            try:
                mensajes = await api.historial(sub_client, com_id, chat_id, botlog.MENSAJES_HISTORIAL)
            except Exception as error:
                log.debug("Botlog: no pude leer el historial de %s: %s", chat_id, error)
                continue
            nuevos = botlog.revisar_historial(self.db, com_id, chat_id, mensajes, momento)
            if nuevos:
                log.info("Botlog: %s mensajes borrados en %s", len(nuevos), chat_id)

    async def avisar_borrados(self, sub_client, com_id) -> None:
        """Manda al chat del registro los borrados que aún no se han contado (unos pocos cada vez)."""
        registro = moderacion_mod.chat_modlog(self.db, com_id)
        if not registro:
            return
        borrados = botlog.sin_avisar(self.db, com_id, botlog.POR_AVISO + 1)
        if not borrados:
            return
        quedan = botlog.cuantos_sin_avisar(self.db, com_id) - botlog.POR_AVISO
        borrados = borrados[:botlog.POR_AVISO]
        filas = [(tiempo.fecha(b.enviado, "%H:%M"), b.autor, await self.titulo_de_chat(sub_client, b.chat_id),
                  b.por_moderacion, b.texto) for b in borrados]
        try:
            enviados = await self.enviar(sub_client, registro, textos.aviso_borrados(filas, max(quedan, 0)))
        except Exception as error:
            log.warning("Botlog: no pude avisar en el registro de %s: %s", com_id, error)
            return
        botlog.marcar_avisados(self.db, com_id, borrados)
        botlog.apuntar_avisos(self.db, com_id, registro, enviados or [], self.db.ahora())

    async def titulo_de_chat(self, sub_client, chat_id: str) -> str:
        if chat_id not in self.titulos_chat:
            try:
                chat = await sub_client.get_chat(chat_id)
                self.titulos_chat[chat_id] = getattr(chat, "title", None) or "un chat"
            except Exception:
                return "un chat"
        return self.titulos_chat[chat_id]

    async def revisar_raid(self, sub_client, com_id, nuevos: int) -> None:
        """Si entra demasiada gente nueva en poco tiempo, avisa al staff (y, si está encendido,
        pone los chats públicos en solo lectura unos minutos)."""
        cuantos = self.vigilancia_raid.contar(com_id, nuevos, int(self.ajustes.de(com_id).numero("anti-raid-limite")))
        if cuantos is None:
            return
        log.warning("Anti-raid: %s personas nuevas en %s", cuantos, com_id)
        moderacion_mod.apuntar(self.db, com_id, "-", None, moderacion_mod.RAID, f"{cuantos} personas nuevas")
        silenciados = 0
        minutos = int(self.ajustes.de(com_id).numero("anti-raid-minutos")) or 10
        if self.ajustes.de(com_id).si("anti-raid-silencio"):
            silenciados = await self.silenciar_chats(sub_client, com_id, minutos)
        modlog = moderacion_mod.chat_modlog(self.db, com_id)
        if modlog:
            try:
                await self.enviar(sub_client, modlog, textos.aviso_raid(cuantos, moderacion_mod.RAID_VENTANA // 60,
                                                                   silenciados, minutos))
            except Exception as error:
                log.warning("No pude avisar al staff del anti-raid: %s", error)

    async def silenciar_chats(self, sub_client, com_id, minutos: int) -> int:
        """Pone en solo lectura los chats públicos más activos (menos el del staff). Devuelve en
        cuántos lo consiguió. El vigilante los abre otra vez al pasar los minutos (se guardan en
        la base de datos, así un reinicio no deja ningún chat cerrado)."""
        try:
            chats = moderacion_mod.chats_para_silenciar(await api.chats_del_bot(sub_client, com_id),
                                                         self.client.userId)
        except Exception as error:
            log.warning("Anti-raid: no pude ver mis chats: %s", error)
            return 0
        modlog = moderacion_mod.chat_modlog(self.db, com_id)
        hasta = time.time() + minutos * 60
        hechos = 0
        for chat_id in chats:
            if chat_id == modlog:
                continue
            try:
                await self.enviar(sub_client, chat_id, textos.SILENCIO_RAID)
                await api.solo_lectura(sub_client, com_id, chat_id, True)
                moderacion_mod.silenciar(self.db, com_id, chat_id, hasta)
                hechos += 1
            except Exception as error:
                log.warning("Anti-raid: no pude poner en solo lectura %s: %s", chat_id, error)
            await asyncio.sleep(c.PAUSA_SILENCIO)
        log.warning("Anti-raid: %s chats en solo lectura %s minutos", hechos, minutos)
        return hechos

    async def abrir_chats_silenciados(self) -> None:
        """Quita la solo lectura de los chats cerrados por un raid cuando pasa su tiempo."""
        for com_id, chat_id in moderacion_mod.silencios_vencidos(self.db, time.time()):
            sub_client = self.client.get_community_client(int(com_id))
            try:
                await api.solo_lectura(sub_client, com_id, chat_id, False)
            except Exception as error:
                log.warning("Anti-raid: no pude abrir otra vez %s: %s", chat_id, error)
                continue
            moderacion_mod.quitar_silencio(self.db, com_id, chat_id)
            try:
                await self.enviar(sub_client, chat_id, textos.FIN_SILENCIO)
            except Exception as error:
                log.debug("No pude avisar de que %s está abierto: %s", chat_id, error)

    async def revisar_automod(self, event, msg, autor) -> None:
        """El automod: si el mensaje parece saltarse alguna norma, avisa al staff en el chat de
        !modlog (y, si está encendido, se lo recuerda a quien escribió). Si Bigotes es curador y
        está encendido, además borra el mensaje y saca del chat a las cuentas nuevas que hacen
        spam. Nunca toca al staff."""
        if not self.ajustes.de(event.comId).si("automod") or c.es_staff(autor, self.config):
            return
        com_id = str(event.comId)
        activos = {f for f in moderacion_mod.FILTROS if self.ajustes.de(com_id).si(f"automod-{f}")}
        faltas = moderacion_mod.revisar(
            msg.content or "", len(msg.mentionUserIds or []), activos,
            moderacion_mod.palabras_prohibidas(self.db, com_id) if moderacion_mod.PALABRAS in activos else [],
            moderacion_mod.sitios_permitidos(self.db, com_id) if moderacion_mod.ENLACES in activos else [])
        if moderacion_mod.FLOOD in activos:
            flood = self.vigilancia_flood.revisar(msg.chatId, autor.userId, msg.content or "")
            if flood is not None:
                faltas.append(flood)
        if not faltas:
            return
        #el mensaje no siempre trae el rol: antes de hacer nada, se mira si es staff
        perfil = None
        if autor.role is None:
            perfil = await self.consultar_perfil(event.sub_client, autor.userId)
            if perfil is not None and c.es_staff(perfil, self.config):
                return
        nombre = textos.nombre(autor.nickname)
        motivo = ", ".join(textos.NOMBRES_FILTRO.get(f.filtro, f.filtro) for f in faltas)
        acciones = []
        if self.ajustes.de(com_id).si("automod-borrar") and moderacion_mod.hay_que_borrar(faltas) and msg.messageId:
            try:
                await api.borrar_mensaje(event.sub_client, com_id, msg.chatId, msg.messageId,
                                         textos.MOTIVO_BORRADO.format(motivo=motivo))
                acciones.append(textos.BORRADO)
            except Exception as error:
                log.warning("Automod: no pude borrar el mensaje de %s: %s", nombre, error)
                acciones.append(textos.NO_PUDE_BORRAR)
        if (self.ajustes.de(com_id).si("automod-expulsar") and moderacion_mod.hay_que_expulsar(faltas)
                and self.expulsiones.permitir(msg.chatId, autor.userId)):
            if perfil is None:
                perfil = await self.consultar_perfil(event.sub_client, autor.userId)
            if perfil is not None and moderacion_mod.es_cuenta_nueva(getattr(perfil, "created_time", None),
                                                                     time.time()):
                try:
                    await event.sub_client.kick(autor.userId, msg.chatId, True)
                    acciones.append(textos.EXPULSADO)
                    log.info("Automod: saqué del chat %s a la cuenta nueva %s", msg.chatId, nombre)
                except Exception as error:
                    log.warning("Automod: no pude sacar del chat a %s: %s", nombre, error)
                    acciones.append(textos.NO_PUDE_EXPULSAR)
        #de lo mismo, como mucho un aviso cada pocos minutos por persona (el mensaje se borra igual)
        nuevas = [f for f in faltas if self.avisos_automod.permitir(com_id, autor.userId, f.filtro)]
        if not nuevas and textos.EXPULSADO not in acciones:
            return
        for falta in nuevas:
            moderacion_mod.apuntar(self.db, com_id, autor.userId, autor.nickname, moderacion_mod.AUTOMOD,
                                   textos.NOMBRES_FILTRO.get(falta.filtro, falta.filtro)
                                   + (f": {falta.detalle}" if falta.detalle else ""),
                                   msg.content, chat_id=msg.chatId)
        log.info("Automod: %s en %s (%s)%s", nombre, msg.chatId, ", ".join(f.filtro for f in faltas),
                 f" -> {', '.join(acciones)}" if acciones else "")
        modlog = moderacion_mod.chat_modlog(self.db, com_id)
        if modlog:
            try:
                chat = await event.sub_client.get_chat(msg.chatId)
                titulo = getattr(chat, "title", None) or "un chat privado"
            except Exception:
                titulo = "un chat"
            try:
                await self.enviar(event.sub_client, modlog, textos.aviso_automod(
                    nombre, titulo, [(f.filtro, f.detalle) for f in nuevas or faltas], msg.content, acciones))
            except Exception as error:
                log.warning("No pude avisar al staff del automod: %s", error)
        if self.ajustes.de(com_id).si("automod-recordar") and nuevas:
            #si el mensaje ya está borrado, no se le puede responder
            try:
                await self.enviar(event.sub_client, msg.chatId,
                             textos.RECORDATORIOS[nuevas[0].filtro].format(nombre=nombre),
                             replyId=None if textos.BORRADO in acciones else msg.messageId)
            except Exception as error:
                log.warning("No pude recordarle la norma a %s: %s", nombre, error)
