"""Manejadores de eventos del websocket de AltAmino."""

import asyncio
import inspect
import logging
import time
from collections import deque

from altamino.objects.args import wsEvent

from bot import comandos, textos
from bot.amino import api, fotos
from bot.dibujo import estilo
from bot.nucleo import copias, tiempo
from bot.nucleo.ajustes import Ajustes
from bot.nucleo.antispam import Limitador
from bot.nucleo.config import Config
from bot.nucleo.db import BaseDeDatos
from bot.nucleo.tiempo import escribir_duracion, leer_fecha_iso
from bot.sistemas import (
    afk,
    agenda,
    ascensos,
    checkin,
    cumpleanos,
    curiosidades,
    equipo,
    externo,
    logros,
    muro,
    personas,
    resumen,
    tags,
    temporada,
    titulos_amino,
)
from bot.sistemas import bienvenidas as bienvenidas_mod
from bot.sistemas import clanes as clanes_mod
from bot.sistemas import encuestas as encuestas_mod
from bot.sistemas import ia as ia_mod
from bot.sistemas import jefes as jefes_mod
from bot.sistemas import moderacion as moderacion_mod
from bot.sistemas import retos as retos_mod
from bot.sistemas import seguir as seguir_mod
from bot.sistemas import sorteos as sorteos_mod
from bot.sistemas import trivia as trivia_mod
from bot.sistemas.borrados import RegistroBorrados
from bot.sistemas.ia import IA
from bot.sistemas.juegos.adivina import GestorAdivina
from bot.sistemas.juegos.ahorcado import GestorAhorcado
from bot.sistemas.juegos.base import GestorPartidas
from bot.sistemas.juegos.blackjack import GestorBlackjack
from bot.sistemas.juegos.encadenada import GestorEncadenada
from bot.sistemas.matrimonio import GestorPropuestas

log = logging.getLogger("bot")

#tiempo mínimo entre dos bienvenidas a la misma persona en el mismo chat (por si entra y sale)
ESPERA_BIENVENIDA = 300

#si los mensajes no traen el nivel del autor, cada cuántos segundos como mucho lo consulto por persona
ESPERA_CONSULTA_NIVEL = 600

#segundos para responder a la trivia (las pruebas lo acortan)
TIEMPO_TRIVIA = trivia_mod.TIEMPO
#segundos que dura una encuesta abierta (las pruebas lo acortan)
DURACION_ENCUESTA = encuestas_mod.DURACION
#cada cuántos segundos se mira si algún sorteo ha terminado o toca algún recordatorio
#(las pruebas lo acortan)
INTERVALO_VIGILANCIA = 15
#cada cuántos segundos se mira si ha entrado alguien nuevo en la comunidad (para la bienvenida
#en el muro: AltAmino no avisa, así que hay que mirarlo a menudo para que llegue enseguida)
INTERVALO_BIENVENIDAS = 30
#cada cuántos segundos se miran los comentarios nuevos del muro de Bigotes
INTERVALO_MIEMBROS = 300
#cada cuántos segundos sigue Bigotes a otra tanda de miembros (despacio, para no parecer spam)
INTERVALO_SEGUIR = 180
#cada cuántos segundos se mira si el staff ha invitado a Bigotes a ser curador o líder
INTERVALO_ASCENSOS = 300
#anti-raid: pausa entre cerrar un chat y el siguiente
PAUSA_SILENCIO = 0.5
#pausa entre los trozos de un mensaje largo
PAUSA_TROZOS = 0.4
#"Bigotes está escribiendo...": el aviso de fin por el websocket, y cuántos segundos como mucho
#se deja puesto si no llega a contestar
FIN_ESCRIBIENDO = 306
MAXIMO_ESCRIBIENDO = 30
#segundos entre seguir a una persona y a la siguiente
PAUSA_SEGUIR = 0.5
#si no sale ninguno, cuánto más se espera antes de reintentar
ESPERA_SI_FALLA_SEGUIR = 1800
#a partir de qué hora (la del ordenador del bot) se felicitan los cumpleaños
HORA_CUMPLEANOS = 10
#cada cuántos segundos se mira si ha salido una versión nueva de Minecraft
INTERVALO_VERSIONES = 1800
#cada cuántos segundos se repite "estoy aquí" por el websocket (si no, la presencia caduca) y cada
#cuántos se vuelve a encender el interruptor de "en línea" del perfil (dura un día)
INTERVALO_PRESENCIA = 60
INTERVALO_EN_LINEA = 6 * 3600

#eventos de mensaje borrado: True si lo quitó la moderación, False si lo borró su autor
EVENTOS_BORRADO = {
    wsEvent.on_delete_message: False,
    wsEvent.on_text_message_force_removed: True,
    wsEvent.on_chat_removed_message: True,
    wsEvent.on_text_message_removed_by_admin: True,
}

#cuántos IDs de mensaje se recuerdan para no responder dos veces al mismo
MENSAJES_RECORDADOS = 5000
#un mensaje escrito más de estos segundos antes de encender el bot se ignora (por si AltAmino
#manda mensajes viejos al conectarse)
MARGEN_ARRANQUE = 30

#los comandos que responden con una tarjeta firmada con la foto de Bigotes (y los !top-...)
COMANDOS_CON_TARJETA = {"perfil", "ship", "vistazo", "explorar", "coleccion", "mob", "jefe", "atacar", "adivina"}

#los comandos que tardan (IA, servicios de fuera): mientras, se ve "Bigotes está escribiendo..."
#(también con todos los que dibujan una tarjeta, si las tarjetas están activadas)
COMANDOS_LENTOS = {"bigotes", "wiki", "server", "novedades"}

#avisos que la librería sabe leer pero que no sabemos si AltAmino manda (como pasó con los
#borrados). La primera vez que llega cada uno se apunta en la consola, para saber qué funciones
#se pueden construir encima (contestar al muro al momento, entrar al ser invitado...)
AVISOS_A_DESCUBRIR = (
    wsEvent.on_comment, wsEvent.on_reply, wsEvent.on_user_membership, wsEvent.on_vote_up,
    wsEvent.on_chat_tip, wsEvent.on_voice_chat_start, wsEvent.on_video_chat_start,
    wsEvent.on_screen_room_start, wsEvent.on_chat_pin_announcement, wsEvent.on_chat_title_changed,
    wsEvent.on_chat_add_cohost, wsEvent.on_join_request_received, wsEvent.on_strike_message,
)

#roles de AltAmino que cuentan como staff: líder, curador y agente
ROLES_STAFF = {100, 101, 102}


def es_staff(autor, config: Config) -> bool:
    if autor.userId in config.staff_ids:
        return True
    try:
        return int(autor.role or 0) in ROLES_STAFF
    except (TypeError, ValueError):
        return False


def registrar(client, config: Config, db: BaseDeDatos, apagar=None) -> None:
    """Registra los manejadores de eventos en el cliente.

    apagar es una función que apaga el bot (la usa !mantenimiento)."""
    #los ajustes de !config (si no se han cambiado, valen los del .env)
    ajustes = Ajustes(db, config)
    #todas las fechas y horas, con la de la comunidad
    tiempo.usar_zona(ajustes.valor("zona-horaria"))
    limite_comandos = Limitador(ajustes.numero("espera"))

    def dar_formato(texto: str, destacando: bool = True) -> str:
        """Todo lo que escribe Bigotes pasa por aquí: centrado, compacto y con lo importante
        destacado, o sin códigos si el formato está apagado con !config formato no."""
        if ajustes.si("formato"):
            return estilo.vestir(texto, destacando)
        return estilo.quitar_formato(texto)

    limite_bienvenidas = Limitador(ESPERA_BIENVENIDA)
    limite_despedidas = Limitador(ESPERA_BIENVENIDA)
    limite_afk = Limitador(60)
    limite_consultas = Limitador(ESPERA_CONSULTA_NIVEL)
    estado = {"encendido_desde": time.time(), "comandos_respondidos": 0}
    registro_borrados = RegistroBorrados()
    trivia = trivia_mod.GestorTrivia()
    encuestas = encuestas_mod.GestorEncuestas()
    propuestas = GestorPropuestas()
    partidas = GestorPartidas()
    ahorcados = GestorAhorcado()
    blackjack = GestorBlackjack()
    encadenadas = GestorEncadenada()
    adivinanzas = GestorAdivina()
    #quién escribe en cada chat, para saber cuándo hay ambiente para un jefe
    actividad = jefes_mod.Actividad()
    #moderación: el flood de cada persona, los avisos ya dados y la gente nueva (solo en memoria)
    vigilancia_flood = moderacion_mod.Flood()
    avisos_automod = moderacion_mod.Avisados()
    #a la misma persona, como mucho se la saca del mismo chat una vez cada pocos minutos
    expulsiones = moderacion_mod.Avisados()
    vigilancia_raid = moderacion_mod.Raid()
    cerebro = IA(config.ia_clave, config.ia_url)

    async def revisar_sorteos() -> None:
        """Sortea los que ya han terminado y anuncia a los ganadores en su chat."""
        for sorteo in db.sorteos_vencidos(int(time.time())):
            resultado = sorteos_mod.resolver(db, sorteo)
            if resultado is None:
                continue
            respuesta = comandos.resultado_sorteo(sorteo, resultado)
            try:
                sub_client = client.get_community_client(int(sorteo.com_id))
                await enviar(sub_client, sorteo.chat_id, respuesta.texto,
                             mentionUserIds=respuesta.menciones or None)
            except Exception as error:
                log.error("No pude anunciar el sorteo %s: %s", sorteo.id, error)

    async def revisar_recordatorios() -> None:
        """Manda los recordatorios que ya tocan, mencionando a quien los pidió."""
        for recordatorio in db.recordatorios_vencidos(int(time.time())):
            #lo marco antes de enviarlo: si el envío falla, mejor perder uno que mandarlo en bucle
            if not db.marcar_recordatorio_enviado(recordatorio.id):
                continue
            respuesta = comandos.aviso_recordatorio(recordatorio)
            try:
                sub_client = client.get_community_client(int(recordatorio.com_id))
                await enviar(sub_client, recordatorio.chat_id, respuesta.texto,
                             mentionUserIds=respuesta.menciones)
            except Exception as error:
                log.error("No pude mandar el recordatorio %s: %s", recordatorio.id, error)

    async def revisar_cumpleanos() -> None:
        """Felicita, en el chat donde lo guardaron, a quien cumple años hoy."""
        ahora = tiempo.ahora()
        if ahora.hour < HORA_CUMPLEANOS:
            return
        hoy = ahora.date()
        for cumple in db.cumples_sin_felicitar(hoy.year):
            if not cumpleanos.es_hoy(cumple.dia, cumple.mes, hoy):
                continue
            #como los recordatorios: lo marco antes, para no felicitar en bucle si falla el envío
            if not db.marcar_felicitado(cumple.com_id, cumple.user_id, hoy.year):
                continue
            respuesta = comandos.felicitacion(cumple)
            try:
                sub_client = client.get_community_client(int(cumple.com_id))
                await enviar(sub_client, cumple.chat_id, respuesta.texto,
                             mentionUserIds=respuesta.menciones)
                log.info("Felicité el cumpleaños de %s", textos.nombre(cumple.nickname))
            except Exception as error:
                log.error("No pude felicitar el cumpleaños de %s: %s", cumple.user_id, error)

    async def revisar_agenda() -> None:
        """Los avisos de los eventos: un día antes, una hora antes y al empezar."""
        for evento, nivel in agenda.avisos_pendientes(db):
            respuesta = comandos.aviso_evento(db, evento, nivel)
            try:
                sub_client = client.get_community_client(int(evento.com_id))
                await enviar(sub_client, evento.chat_id, respuesta.texto,
                             mentionUserIds=respuesta.menciones or None)
            except Exception as error:
                log.error("No pude avisar del evento %s: %s", evento.id, error)

    async def hacer_copia() -> None:
        """Una copia de seguridad de la base de datos al día (solo si se guarda en un archivo)."""
        if config.ruta_db == ":memory:":
            return
        ruta = copias.copia_de_hoy(db, copias.carpeta_de_copias(config.ruta_db), tiempo.hoy().isoformat())
        if ruta:
            log.info("Copia de seguridad hecha: %s", ruta)

    ultima_revision_versiones = [0.0]

    async def revisar_versiones() -> None:
        """Avisa en los chats elegidos con !novedades cuando sale una versión de Minecraft."""
        chats = db.ajustes_que_empiezan(comandos.CLAVE_NOVEDADES)
        ahora = time.time()
        if not chats or ahora - ultima_revision_versiones[0] < INTERVALO_VERSIONES:
            return
        ultima_revision_versiones[0] = ahora
        estable, snapshot = await externo.ultimas_versiones()
        avisos = []
        for tipo, version in (("estable", estable), ("snapshot", snapshot)):
            if not version:
                continue
            anterior = db.ajuste(f"mc_{tipo}")
            db.guardar_ajuste(f"mc_{tipo}", version)
            #la primera vez solo se apunta: no se avisa de lo que ya había
            if anterior is not None and anterior != version:
                avisos.append(textos.version_nueva(tipo, version))
        for aviso in avisos:
            for clave, chat_id in chats.items():
                com_id = clave.removeprefix(comandos.CLAVE_NOVEDADES)
                try:
                    await enviar(client.get_community_client(int(com_id)), chat_id, aviso)
                except Exception as error:
                    log.error("No pude avisar de la versión nueva en %s: %s", chat_id, error)

    #comunidades donde está trabajando el bot (las de los mensajes que llegan), y cuándo se miró
    #por última vez su lista de miembros
    comunidades: set[str] = {str(config.comunidad_id)} if config.comunidad_id else set()
    ultima_revision_miembros: dict[str, float] = {}

    async def revisar_bienvenidas() -> None:
        """Da la bienvenida en el muro a quien ha entrado en la comunidad desde la última vez. De
        paso cuenta la gente nueva para el anti-raid."""
        dar_bienvenida, anti_raid = ajustes.si("bienvenida-muro"), ajustes.si("anti-raid")
        if not dar_bienvenida and not anti_raid:
            return
        ahora = time.time()
        for com_id in list(comunidades):
            if ahora - ultima_revision_miembros.get(com_id, 0) < INTERVALO_BIENVENIDAS:
                continue
            ultima_revision_miembros[com_id] = ahora
            sub_client = client.get_community_client(int(com_id))
            #de paso, el staff queda consultado de antemano: así la bienvenida del chat no espera
            await equipo.actual(sub_client, com_id)
            perfiles = await api.miembros(sub_client, com_id, "recent", bienvenidas_mod.CANTIDAD)
            nuevos = 0
            if db.comunidad_vista(com_id):
                nuevos = len(db.miembros_no_vistos(
                    com_id, [p.get("uid") for p in perfiles if p.get("uid") and p.get("uid") != client.userId]))
            saludar = bienvenidas_mod.a_quien_saludar(db, com_id, perfiles, client.userId, ahora)
            if anti_raid:
                await revisar_raid(sub_client, com_id, nuevos)
            if not dar_bienvenida:
                continue
            for user_id, nick in saludar:
                try:
                    texto = await bienvenidas_mod.mensaje(db, ajustes, sub_client, com_id, nick, en_muro=True)
                    texto = dar_formato(texto)
                    await api.comentar_en_muro(sub_client, com_id, user_id, texto)
                    log.info("Bienvenida en el muro de %s", textos.nombre(nick))
                except Exception as error:
                    log.warning("No pude dar la bienvenida en el muro de %s: %s", user_id, error)

    async def revisar_raid(sub_client, com_id, nuevos: int) -> None:
        """Si entra demasiada gente nueva en poco tiempo, avisa al staff (y, si está encendido,
        pone los chats públicos en solo lectura unos minutos)."""
        cuantos = vigilancia_raid.contar(com_id, nuevos, int(ajustes.numero("anti-raid-limite")))
        if cuantos is None:
            return
        log.warning("Anti-raid: %s personas nuevas en %s", cuantos, com_id)
        moderacion_mod.apuntar(db, com_id, "-", None, moderacion_mod.RAID, f"{cuantos} personas nuevas")
        silenciados = 0
        minutos = int(ajustes.numero("anti-raid-minutos")) or 10
        if ajustes.si("anti-raid-silencio"):
            silenciados = await silenciar_chats(sub_client, com_id, minutos)
        modlog = moderacion_mod.chat_modlog(db, com_id)
        if modlog:
            try:
                await enviar(sub_client, modlog, textos.aviso_raid(cuantos, moderacion_mod.RAID_VENTANA // 60,
                                                                   silenciados, minutos))
            except Exception as error:
                log.warning("No pude avisar al staff del anti-raid: %s", error)

    async def silenciar_chats(sub_client, com_id, minutos: int) -> int:
        """Pone en solo lectura los chats públicos más activos (menos el del staff). Devuelve en
        cuántos lo consiguió. El vigilante los abre otra vez al pasar los minutos (se guardan en
        la base de datos, así un reinicio no deja ningún chat cerrado)."""
        try:
            chats = moderacion_mod.chats_para_silenciar(await api.chats_del_bot(sub_client, com_id))
        except Exception as error:
            log.warning("Anti-raid: no pude ver mis chats: %s", error)
            return 0
        modlog = moderacion_mod.chat_modlog(db, com_id)
        hasta = time.time() + minutos * 60
        hechos = 0
        for chat_id in chats:
            if chat_id == modlog:
                continue
            try:
                await enviar(sub_client, chat_id, textos.SILENCIO_RAID)
                await api.solo_lectura(sub_client, com_id, chat_id, True)
                moderacion_mod.silenciar(db, com_id, chat_id, hasta)
                hechos += 1
            except Exception as error:
                log.warning("Anti-raid: no pude poner en solo lectura %s: %s", chat_id, error)
            await asyncio.sleep(PAUSA_SILENCIO)
        log.warning("Anti-raid: %s chats en solo lectura %s minutos", hechos, minutos)
        return hechos

    async def abrir_chats_silenciados() -> None:
        """Quita la solo lectura de los chats cerrados por un raid cuando pasa su tiempo."""
        for com_id, chat_id in moderacion_mod.silencios_vencidos(db, time.time()):
            sub_client = client.get_community_client(int(com_id))
            try:
                await api.solo_lectura(sub_client, com_id, chat_id, False)
            except Exception as error:
                log.warning("Anti-raid: no pude abrir otra vez %s: %s", chat_id, error)
                continue
            moderacion_mod.quitar_silencio(db, com_id, chat_id)
            try:
                await enviar(sub_client, chat_id, textos.FIN_SILENCIO)
            except Exception as error:
                log.debug("No pude avisar de que %s está abierto: %s", chat_id, error)

    async def publicar_resumen() -> None:
        """Cada domingo por la tarde, el resumen de la semana en los chats elegidos."""
        for com_id, chat_id in resumen.toca_publicar(db):
            try:
                sub_client = client.get_community_client(int(com_id))
                foto = await foto_del_bot(sub_client, com_id) if ajustes.si("tarjetas") else None
                respuesta = await comandos.mensaje_resumen(db, com_id, sub_client, foto, ajustes.si("tarjetas"))
                if isinstance(respuesta, comandos.Respuesta) and respuesta.imagen:
                    await enviar_imagen(sub_client, chat_id, textos.PIE_TOP.format(
                        subtitulo=textos.SUBTITULO_RESUMEN), respuesta.imagen)
                    texto = respuesta.texto
                else:
                    texto = respuesta
                await enviar(sub_client, chat_id, texto)
                log.info("Resumen semanal publicado en la comunidad %s", com_id)
            except Exception as error:
                log.error("No pude publicar el resumen semanal: %s", error)

    async def revisar_retos() -> None:
        """Cada lunes: los resultados del reto de la semana pasada y el tema del nuevo."""
        for resultados, nuevo in retos_mod.toca(db):
            sub_client = client.get_community_client(int(nuevo.com_id))
            for resultado in resultados:
                try:
                    await contestar(sub_client, resultado.reto.chat_id, comandos.actividades.anuncio_reto(resultado))
                except Exception as error:
                    log.error("No pude anunciar el final del reto: %s", error)
            try:
                await enviar(sub_client, nuevo.chat_id, textos.reto_nuevo(nuevo.tema, retos_mod.PREMIO_GANADOR))
                log.info("Reto semanal en la comunidad %s: %s", nuevo.com_id, nuevo.tema)
            except Exception as error:
                log.error("No pude anunciar el reto nuevo: %s", error)

    async def publicar_dato() -> None:
        """Cada día a mediodía, el dato curioso en los chats elegidos."""
        for com_id, chat_id in curiosidades.toca_publicar(db):
            try:
                await enviar(client.get_community_client(int(com_id)), chat_id,
                             textos.dato(curiosidades.del_dia(), del_dia=True))
            except Exception as error:
                log.error("No pude publicar el dato del día: %s", error)

    async def revisar_encadenadas() -> None:
        """Las palabras encadenadas sin palabra nueva en un minuto: gana el último que acertó."""
        for chat_id, partida in encadenadas.caducadas():
            try:
                await enviar(client.get_community_client(int(partida.com_id)), chat_id,
                             comandos.juegos.fin_encadenada(partida))
            except Exception as error:
                log.error("No pude cerrar la palabra encadenada de %s: %s", chat_id, error)

    ultima_presencia = [0.0]
    en_linea_desde: dict[str, float] = {}

    async def mantener_en_linea() -> None:
        """Que Bigotes salga en línea en sus comunidades mientras está encendido."""
        if not ajustes.si("en-linea"):
            return
        ahora = time.time()
        if ahora - ultima_presencia[0] < INTERVALO_PRESENCIA:
            return
        ultima_presencia[0] = ahora
        for com_id in list(comunidades):
            try:
                await client.online(int(com_id))
            except Exception as error:
                log.warning("No pude marcarme en línea en %s: %s", com_id, error)
            if ahora - en_linea_desde.get(com_id, 0) < INTERVALO_EN_LINEA or not client.userId:
                continue
            en_linea_desde[com_id] = ahora
            try:
                await api.poner_en_linea(client.get_community_client(int(com_id)), com_id, client.userId)
                log.info("En línea en la comunidad %s", com_id)
            except Exception as error:
                log.warning("No pude encender el «en línea» del perfil en %s: %s", com_id, error)

    ultima_tanda_seguir: dict[str, float] = {}

    async def seguir_miembros() -> None:
        """Bigotes sigue a quien acaba de entrar y, poco a poco, a todos los demás miembros."""
        if not ajustes.si("seguir") or not client.userId:
            return
        ahora = time.time()
        for com_id in list(comunidades):
            if ahora - ultima_tanda_seguir.get(com_id, 0) < INTERVALO_SEGUIR:
                continue
            ultima_tanda_seguir[com_id] = ahora
            sub_client = client.get_community_client(int(com_id))
            #primero los que acaban de entrar; después, una página más de los antiguos
            perfiles = await api.miembros(sub_client, com_id, "recent", seguir_mod.RECIENTES)
            posicion = seguir_mod.cursor(db, com_id)
            antiguos = []
            if posicion is not None:
                antiguos = await api.miembros(sub_client, com_id, "recent", seguir_mod.POR_VUELTA, posicion)
            ids = seguir_mod.a_quien_seguir(db, com_id, perfiles + antiguos, client.userId)
            #si no salió ninguno (sin conexión, AltAmino caído...), la próxima vuelta repite la página
            if ids and not await seguir_tanda(sub_client, com_id, ids):
                continue
            if posicion is not None:
                seguir_mod.avanzar(db, com_id, len(antiguos))
                if not antiguos:
                    log.info("Ya sigo a todos los miembros de la comunidad %s (%s)", com_id,
                             seguir_mod.cuantos(db, com_id))

    async def seguir_tanda(sub_client, com_id, ids: list[str]) -> bool:
        """Sigue a cada uno (AltAmino no tiene la de seguir a varios de golpe), con una pausa
        entre uno y otro. False si no salió ninguno: entonces no se apunta a nadie y se espera
        un buen rato antes de reintentar."""
        resultados = {}
        for i, uid in enumerate(ids):
            if i:
                await asyncio.sleep(PAUSA_SEGUIR)
            try:
                resultados[uid] = seguir_mod.fue_bien(await api.seguir(sub_client, com_id, uid))
            except Exception as error:
                log.debug("No pude seguir a %s: %s", uid, error)
                resultados[uid] = False
                if seguir_mod.no_existe(error):
                    break
        bien = [uid for uid, ok in resultados.items() if ok]
        if not bien:
            ultima_tanda_seguir[com_id] = time.time() + ESPERA_SI_FALLA_SEGUIR
            log.warning("No pude seguir a nadie en %s; lo reintento dentro de %s minutos", com_id,
                        int((ESPERA_SI_FALLA_SEGUIR + INTERVALO_SEGUIR) // 60))
            return False
        seguir_mod.apuntar(db, com_id, bien)
        seguir_mod.apuntar(db, com_id, [uid for uid, ok in resultados.items() if not ok], bien=False)
        log.info("Ahora sigo a %s de %s miembros más en %s", len(bien), len(ids), com_id)
        return True

    ultima_revision_ascensos: dict[str, float] = {}

    async def aceptar_ascensos() -> None:
        """Acepta las invitaciones del staff a curador o líder (nunca a agente ni a dueño)."""
        if not ajustes.si("aceptar-ascensos"):
            return
        ahora = time.time()
        for com_id in list(comunidades):
            if ahora - ultima_revision_ascensos.get(com_id, 0) < INTERVALO_ASCENSOS:
                continue
            ultima_revision_ascensos[com_id] = ahora
            sub_client = client.get_community_client(int(com_id))
            for aviso in await api.avisos_pendientes(sub_client, com_id):
                rango = ascensos.rango_aceptable(aviso)
                if rango is None:
                    if aviso.get("type") == ascensos.INVITACION:
                        log.warning("Invitación al staff que no acepto en %s: %s", com_id, aviso.get("title"))
                    continue
                try:
                    bien = ascensos.fue_bien(await api.aceptar_aviso(sub_client, com_id, aviso["noticeId"]))
                except Exception as error:
                    log.warning("No pude aceptar ser %s en %s: %s", rango, com_id, error)
                    continue
                if bien:
                    log.info("Ahora soy %s en la comunidad %s", rango, com_id)
                    equipo.olvidar()

    async def hacer_check_in() -> None:
        """El check-in diario de Bigotes en cada comunidad (una vez al día; si falla, mañana)."""
        if not ajustes.si("check-in"):
            return
        for com_id in list(comunidades):
            if not checkin.toca(db, com_id):
                continue
            checkin.apuntar(db, com_id)
            try:
                respuesta = await api.check_in(client.get_community_client(int(com_id)), com_id,
                                               checkin.minutos_zona())
            except Exception as error:
                log.warning("No pude hacer el check-in en %s: %s", com_id, error)
                continue
            bien, dias = checkin.resultado(respuesta)
            if bien:
                log.info("Check-in hecho en la comunidad %s%s", com_id, f" ({dias} {'día seguido' if dias == 1 else 'días seguidos'})" if dias else "")
            else:
                log.warning("AltAmino no aceptó el check-in en %s: %s", com_id,
                            respuesta.get("api:message") or respuesta.get("api:statuscode"))
                continue
            #después, las tarjetas de la lotería del check-in
            try:
                respuesta = await api.loteria(client.get_community_client(int(com_id)), com_id,
                                              checkin.minutos_zona())
            except Exception as error:
                log.warning("No pude jugar la lotería del check-in en %s: %s", com_id, error)
                continue
            bien, monedas = checkin.premio_loteria(respuesta)
            if bien:
                checkin.apuntar_loteria(db, com_id, monedas)
                log.info("Lotería del check-in en %s: %s", com_id,
                         f"+{monedas:g} monedas" if monedas else "sin premio esta vez")
            else:
                log.warning("AltAmino no aceptó la lotería del check-in en %s: %s", com_id,
                            respuesta.get("api:message") or respuesta.get("api:statuscode"))

    async def poner_titulos() -> None:
        """Los títulos de AltAmino ganados (si Bigotes es staff y el ajuste está encendido)."""
        if ajustes.si("titulos-amino"):
            await titulos_amino.poner_pendientes(db, lambda com_id: client.get_community_client(int(com_id)))

    async def revisar_adivinanzas() -> None:
        """Las pistas de "adivina el mob" y, si nadie acierta, cuál era."""
        for chat_id, partida, fin in adivinanzas.revisar():
            try:
                await enviar(client.get_community_client(int(partida.com_id)), chat_id,
                             comandos.coleccion.aviso_adivina(partida, fin))
            except Exception as error:
                log.error("No pude dar la pista en %s: %s", chat_id, error)

    async def revisar_partidas() -> None:
        """Las partidas en las que alguien lleva 5 minutos sin mover: pierde quien tenía el turno."""
        for chat_id, partida in partidas.caducadas():
            try:
                texto = comandos.mesa.caducada(db, partida.com_id, partida)
                await enviar(client.get_community_client(int(partida.com_id)), chat_id, texto)
            except Exception as error:
                log.error("No pude cerrar la partida abandonada de %s: %s", chat_id, error)

    ultima_revision_muro: dict[str, float] = {}

    async def revisar_muro() -> None:
        """Contesta a los comentarios nuevos del muro de Bigotes."""
        if not ajustes.si("responder-muro") or not client.userId:
            return
        ahora = time.time()
        for com_id in list(comunidades):
            if ahora - ultima_revision_muro.get(com_id, 0) < INTERVALO_MIEMBROS:
                continue
            ultima_revision_muro[com_id] = ahora
            sub_client = client.get_community_client(int(com_id))
            comentarios = await api.comentarios_del_muro(sub_client, com_id, client.userId)
            for comentario in muro.a_cuales_contestar(db, com_id, comentarios, client.userId):
                nick = (comentario.get("author") or {}).get("nickname")
                texto = muro.respuesta(textos.nombre(nick))
                texto = dar_formato(texto)
                try:
                    await api.comentar_en_muro(sub_client, com_id, client.userId, texto, comentario["commentId"])
                    log.info("Contesté en mi muro a %s", textos.nombre(nick))
                except Exception as error:
                    log.warning("No pude contestar en mi muro: %s", error)

    async def cerrar_temporadas() -> None:
        """Al empezar un mes, el podio de la temporada anterior: en el chat del resumen semanal o,
        si no hay, en el de los jefes (si tampoco, los premios se dan igual, sin anunciarlo)."""
        for cierre in temporada.cerrar_pendientes(db):
            chat_id = resumen.chat(db, cierre.com_id) or jefes_mod.chat(db, cierre.com_id)
            log.info("Temporada %s cerrada en la comunidad %s", cierre.temporada, cierre.com_id)
            #el mejor clan de la temporada también se lleva su premio
            ganador = clanes_mod.premiar_temporada(db, cierre.com_id, cierre.temporada)
            anuncios = []
            if cierre.podio:
                anuncios.append(comandos.temporada.anuncio_cierre(cierre))
            if ganador is not None:
                anuncios.append(comandos.clanes.anuncio_ganador(*ganador, cierre.temporada))
            if not chat_id:
                continue
            for anuncio in anuncios:
                try:
                    await contestar(client.get_community_client(int(cierre.com_id)), chat_id, anuncio)
                except Exception as error:
                    log.error("No pude anunciar el final de la temporada: %s", error)

    async def revisar_jefes() -> None:
        """Los jefes: los que aparecen solos, el resumen de los golpes y los que se escapan."""
        for suceso in jefes_mod.revisar(db, actividad, INTERVALO_VIGILANCIA):
            combate = suceso.combate
            try:
                sub_client = client.get_community_client(int(combate.com_id))
                tarjetas = ajustes.si("tarjetas") and isinstance(suceso, jefes_mod.Aparicion)
                foto = await foto_del_bot(sub_client, combate.com_id) if tarjetas else None
                respuesta = await comandos.jefes.anuncio(suceso, foto, tarjetas, db.ahora())
                await contestar(sub_client, combate.chat_id, respuesta)
                if isinstance(suceso, jefes_mod.Aparicion):
                    log.info("Ha aparecido %s en %s", combate.jefe.nombre, combate.chat_id)
            except Exception as error:
                log.error("No pude anunciar lo del jefe en %s: %s", combate.chat_id, error)

    async def vigilar() -> None:
        #sorteos y recordatorios están en la base de datos, así que esto sigue funcionando
        #tras un reinicio: lo que venció con el bot apagado se resuelve al volver a encenderlo
        while True:
            await asyncio.sleep(INTERVALO_VIGILANCIA)
            for revisar in (mantener_en_linea, revisar_sorteos, revisar_recordatorios, revisar_cumpleanos,
                            revisar_bienvenidas, revisar_versiones, revisar_agenda, revisar_muro,
                            publicar_resumen, revisar_retos, publicar_dato, revisar_partidas,
                            revisar_encadenadas, revisar_adivinanzas, revisar_jefes, cerrar_temporadas, poner_titulos, hacer_check_in, seguir_miembros, aceptar_ascensos, abrir_chats_silenciados,
                            hacer_copia):
                try:
                    await revisar()
                except Exception as error:
                    log.error("Fallo en %s: %s", revisar.__name__, error)

    try:
        asyncio.get_running_loop().create_task(vigilar())
    except RuntimeError:
        #sin bucle de asyncio en marcha (no pasa al arrancar el bot normalmente)
        log.warning("No pude empezar a vigilar los sorteos y recordatorios")

    #chats donde se ve "Bigotes está escribiendo...": chat -> (comunidad, cuándo empezó)
    escribiendo_en: dict[str, tuple[int, float]] = {}

    async def escribiendo(com_id, chat_id: str) -> None:
        """Que en el chat se vea "Bigotes está escribiendo..." mientras prepara algo que tarda.
        Se quita al enviar la respuesta (AltAmino no lo quita solo), o a los
        MAXIMO_ESCRIBIENDO segundos si no llega a contestar. Es solo un detalle: si falla, no
        pasa nada."""
        try:
            await client.typing(chat_id, int(com_id))
        except Exception as error:
            log.debug("No pude ponerme a escribir en %s: %s", chat_id, error)
            return
        momento = time.time()
        escribiendo_en[chat_id] = (int(com_id), momento)

        async def parar_si_sigue():
            await asyncio.sleep(MAXIMO_ESCRIBIENDO)
            if escribiendo_en.get(chat_id, (0, None))[1] == momento:
                await dejar_de_escribir(chat_id)

        asyncio.create_task(parar_si_sigue())

    async def dejar_de_escribir(chat_id: str) -> None:
        """Quita el "escribiendo..." de ese chat, si Bigotes lo había puesto. La librería solo
        sabe empezar; para terminar se manda el aviso de fin (306) por el websocket."""
        if chat_id not in escribiendo_en:
            return
        com_id, _ = escribiendo_en.pop(chat_id)
        datos = {
            "actions": ["Typing"],
            "threadId": chat_id,
            "target": f"ndc://x{com_id}/chat-thread/{chat_id}",
            "params": {"threadType": 2},
            "ndcId": com_id,
            "id": str(int(time.time() * 1000)),
        }
        try:
            await client.ws_send(req_t=FIN_ESCRIBIENDO, o=datos)
        except Exception as error:
            log.debug("No pude dejar de escribir en %s: %s", chat_id, error)

    async def enviar(sub_client, chat_id: str, texto: str, destacando: bool = True, **opciones) -> None:
        """Todos los mensajes salen por aquí, así el formato se puede apagar en un solo sitio. Si
        no cabe en la pantalla del móvil, se manda en varios mensajes (por secciones): la cita
        va en el primero y cada mención en el trozo donde sale su nombre."""
        trozos = estilo.partir(dar_formato(texto, destacando), int(ajustes.numero("lineas-mensaje")))
        menciones = opciones.pop("mentionUserIds", None)
        try:
            for i, trozo in enumerate(trozos):
                if i:
                    opciones.pop("replyId", None)
                    await asyncio.sleep(PAUSA_TROZOS)
                suyas = menciones if len(trozos) == 1 or (menciones and estilo.INICIO_MENCION in trozo) else None
                await sub_client.send_message(chat_id, trozo, mentionUserIds=suyas, **opciones)
        finally:
            await dejar_de_escribir(chat_id)

    async def enviar_imagen(sub_client, chat_id: str, texto: str, imagen: bytes,
                            reply_id: str | None = None, menciones: list[str] | None = None) -> None:
        """Imagen y texto en un mismo mensaje (si el texto es largo, lo que no cabe va detrás)."""
        trozos = estilo.partir(dar_formato(texto), int(ajustes.numero("lineas-mensaje")))
        try:
            await api.enviar_imagen(sub_client, sub_client.comId, chat_id, trozos[0], imagen, reply_id, menciones)
            for trozo in trozos[1:]:
                await asyncio.sleep(PAUSA_TROZOS)
                await sub_client.send_message(chat_id, trozo)
        finally:
            await dejar_de_escribir(chat_id)

    async def contestar(sub_client, chat_id: str, respuesta, reply_id: str | None = None) -> None:
        """Manda una respuesta de un comando o de un juego: texto, texto con menciones, o una
        imagen con su texto (si la imagen no se puede enviar, va el texto completo). Después,
        los mensajes privados que lleve (por ejemplo, las fichas del dominó)."""
        if not isinstance(respuesta, comandos.Respuesta):
            await enviar(sub_client, chat_id, respuesta, replyId=reply_id)
            return
        enviada = False
        if respuesta.imagen:
            try:
                await enviar_imagen(sub_client, chat_id, respuesta.texto, respuesta.imagen, reply_id,
                                    respuesta.menciones or None)
                enviada = True
            except Exception as error:
                log.warning("No pude enviar la imagen, mando el texto: %s", error)
        if not enviada:
            #si la imagen falló, va el texto completo (respaldo)
            texto = (respuesta.respaldo or respuesta.texto) if respuesta.imagen else respuesta.texto
            await enviar(sub_client, chat_id, texto, replyId=reply_id, mentionUserIds=respuesta.menciones or None)
        for user_id, texto in respuesta.privados.items():
            try:
                await enviar_privado(sub_client, user_id, texto)
            except Exception as error:
                log.warning("No pude mandar un mensaje privado a %s: %s", user_id, error)

    async def enviar_privado(sub_client, user_id: str, texto: str) -> None:
        """Un mensaje privado. El chat privado con cada persona se abre una vez y se recuerda; si ya
        no sirve (porque esa persona lo dejó), se abre otro."""
        com_id = str(sub_client.comId)
        clave = f"privado:{com_id}:{user_id}"
        texto = dar_formato(texto)
        chat_privado = db.ajuste(clave)
        if chat_privado:
            try:
                await sub_client.send_message(chat_privado, texto)
                return
            except Exception:
                db.guardar_ajuste(clave, None)
        chat_privado = await api.abrir_chat_privado(sub_client, com_id, user_id, texto)
        if chat_privado:
            db.guardar_ajuste(clave, chat_privado)

    async def consultar_perfil(sub_client, user_id: str):
        """El perfil de AltAmino de un miembro, o None si no se pudo consultar."""
        try:
            return await sub_client.get_user_info(user_id)
        except Exception as error:
            log.warning("No pude ver el perfil de %s: %s", user_id, error)
            return None

    #la foto de perfil de Bigotes en cada comunidad: (enlace, cuándo se miró)
    fotos_bot: dict[str, tuple[str | None, float]] = {}

    async def precargar_foto_bot(sub_client, com_id) -> None:
        """Deja lista la foto de Bigotes (solo pregunta a AltAmino si no la tiene de hace menos
        de una hora)."""
        try:
            fotos.precargar(await foto_del_bot(sub_client, com_id))
        except Exception as error:
            log.warning("No pude preparar la foto de Bigotes: %s", error)

    async def foto_del_bot(sub_client, com_id) -> str | None:
        """El enlace de la foto que tiene Bigotes en su perfil. Se mira como mucho una vez por hora,
        así si le cambias la foto en la app, las tarjetas la cogen sola."""
        guardada = fotos_bot.get(str(com_id))
        if guardada and time.time() - guardada[1] < 3600:
            return guardada[0]
        perfil = await consultar_perfil(sub_client, client.userId)
        enlace = getattr(perfil, "icon", None)
        fotos_bot[str(com_id)] = (enlace, time.time())
        return enlace

    async def revisar_nivel(event, autor) -> None:
        """Si el autor ha subido de nivel en AltAmino desde la última vez, lo anuncio."""
        nivel = autor.level
        #si el mensaje no trae el nivel, lo consulto, pero como mucho cada pocos minutos por persona
        if nivel is None and limite_consultas.permitir(event.comId, autor.userId):
            perfil = await consultar_perfil(event.sub_client, autor.userId)
            nivel = getattr(perfil, "level", None)
        if nivel is None:
            return
        try:
            nivel = int(nivel)
        except (TypeError, ValueError):
            return
        anterior = db.actualizar_nivel(event.comId, autor.userId, nivel)
        #la primera vez que veo a alguien solo apunto su nivel, no lo anuncio
        if anterior is not None and nivel > anterior:
            nombre = textos.nombre(autor.nickname)
            await enviar(event.sub_client, event.message.chatId,
                         textos.SUBIDA_NIVEL.format(nombre=nombre, nivel=nivel))

    #los últimos mensajes vistos: si AltAmino manda uno otra vez (por ejemplo al reconectarse
    #tras un error), no se responde dos veces
    ultimos_ids: deque[str] = deque(maxlen=MENSAJES_RECORDADOS)
    ids_vistos: set[str] = set()

    def repetido(message_id: str | None) -> bool:
        if not message_id:
            return False
        if message_id in ids_vistos:
            return True
        if len(ultimos_ids) == ultimos_ids.maxlen:
            ids_vistos.discard(ultimos_ids[0])
        ultimos_ids.append(message_id)
        ids_vistos.add(message_id)
        return False

    def debe_ignorar(event) -> bool:
        #ignoro mis propios mensajes (para no responderme en bucle), los de otras comunidades
        #y los eventos que no tienen comunidad
        if event.message.author.userId == client.userId:
            return True
        if config.comunidad_id and str(event.comId) != str(config.comunidad_id):
            return True
        if event.sub_client is None:
            return True
        #los escritos antes de encender el bot
        escrito = leer_fecha_iso(event.message.createdTime)
        if escrito is not None and escrito < estado["encendido_desde"] - MARGEN_ARRANQUE:
            return True
        return repetido(event.message.messageId)

    async def revisar_automod(event, msg, autor) -> None:
        """El automod: si el mensaje parece saltarse alguna norma, avisa al staff en el chat de
        !modlog (y, si está encendido, se lo recuerda a quien escribió). Si Bigotes es curador y
        está encendido, además borra el mensaje y saca del chat a las cuentas nuevas que hacen
        spam. Nunca toca al staff."""
        if not ajustes.si("automod") or es_staff(autor, config):
            return
        com_id = str(event.comId)
        activos = {f for f in moderacion_mod.FILTROS if ajustes.si(f"automod-{f}")}
        faltas = moderacion_mod.revisar(
            msg.content or "", len(msg.mentionUserIds or []), activos,
            moderacion_mod.palabras_prohibidas(db, com_id) if moderacion_mod.PALABRAS in activos else [],
            moderacion_mod.sitios_permitidos(db, com_id) if moderacion_mod.ENLACES in activos else [])
        if moderacion_mod.FLOOD in activos:
            flood = vigilancia_flood.revisar(msg.chatId, autor.userId, msg.content or "")
            if flood is not None:
                faltas.append(flood)
        if not faltas:
            return
        #el mensaje no siempre trae el rol: antes de hacer nada, se mira si es staff
        perfil = None
        if autor.role is None:
            perfil = await consultar_perfil(event.sub_client, autor.userId)
            if perfil is not None and es_staff(perfil, config):
                return
        nombre = textos.nombre(autor.nickname)
        motivo = ", ".join(textos.NOMBRES_FILTRO.get(f.filtro, f.filtro) for f in faltas)
        acciones = []
        if ajustes.si("automod-borrar") and moderacion_mod.hay_que_borrar(faltas) and msg.messageId:
            try:
                await api.borrar_mensaje(event.sub_client, com_id, msg.chatId, msg.messageId,
                                         textos.MOTIVO_BORRADO.format(motivo=motivo))
                acciones.append(textos.BORRADO)
            except Exception as error:
                log.warning("Automod: no pude borrar el mensaje de %s: %s", nombre, error)
                acciones.append(textos.NO_PUDE_BORRAR)
        if (ajustes.si("automod-expulsar") and moderacion_mod.hay_que_expulsar(faltas)
                and expulsiones.permitir(msg.chatId, autor.userId)):
            if perfil is None:
                perfil = await consultar_perfil(event.sub_client, autor.userId)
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
        nuevas = [f for f in faltas if avisos_automod.permitir(com_id, autor.userId, f.filtro)]
        if not nuevas and textos.EXPULSADO not in acciones:
            return
        for falta in nuevas:
            moderacion_mod.apuntar(db, com_id, autor.userId, autor.nickname, moderacion_mod.AUTOMOD,
                                   textos.NOMBRES_FILTRO.get(falta.filtro, falta.filtro)
                                   + (f": {falta.detalle}" if falta.detalle else ""),
                                   msg.content, chat_id=msg.chatId)
        log.info("Automod: %s en %s (%s)%s", nombre, msg.chatId, ", ".join(f.filtro for f in faltas),
                 f" -> {', '.join(acciones)}" if acciones else "")
        modlog = moderacion_mod.chat_modlog(db, com_id)
        if modlog:
            try:
                chat = await event.sub_client.get_chat(msg.chatId)
                titulo = getattr(chat, "title", None) or "un chat privado"
            except Exception:
                titulo = "un chat"
            try:
                await enviar(event.sub_client, modlog, textos.aviso_automod(
                    nombre, titulo, [(f.filtro, f.detalle) for f in nuevas or faltas], msg.content, acciones))
            except Exception as error:
                log.warning("No pude avisar al staff del automod: %s", error)
        if ajustes.si("automod-recordar") and nuevas:
            #si el mensaje ya está borrado, no se le puede responder
            try:
                await enviar(event.sub_client, msg.chatId,
                             textos.RECORDATORIOS[nuevas[0].filtro].format(nombre=nombre),
                             replyId=None if textos.BORRADO in acciones else msg.messageId)
            except Exception as error:
                log.warning("No pude recordarle la norma a %s: %s", nombre, error)

    def respondido_de(msg) -> dict | None:
        """El mensaje al que responde este, si responde a alguno."""
        respondido = msg.replyMessage if isinstance(msg.replyMessage, dict) else None
        if not respondido:
            return None
        autor = respondido.get("author") or {}
        return {"user_id": autor.get("uid") or respondido.get("uid"), "nickname": autor.get("nickname"),
                "texto": respondido.get("content"), "message_id": respondido.get("messageId")}

    async def anunciar_logros(event, chat_id: str, autor) -> None:
        """Si con este mensaje (o el comando que pedía) alguien ha conseguido un logro, se anuncia."""
        try:
            for logro in logros.revisar(db, str(event.comId), autor.userId):
                await enviar(event.sub_client, chat_id, textos.logro_desbloqueado(
                    textos.nombre(autor.nickname), logro.nombre, logro.descripcion))
            #igual con los premios del pase de temporada
            cobrados = temporada.cobrar_pase(db, str(event.comId), autor.userId, autor.nickname)
            for mensaje in comandos.temporada.cobros(textos.nombre(autor.nickname), cobrados):
                await enviar(event.sub_client, chat_id, mensaje)
        except Exception as error:
            log.warning("No pude revisar los logros de %s: %s", autor.userId, error)

    async def revisar_afk(event, msg, autor, separado) -> None:
        """Quien vuelve deja de estar AFK (salvo con el propio !afk), y quien menciona a alguien AFK
        se entera de que no está."""
        com_id = str(event.comId)
        if separado is None or separado[0] != "afk":
            vuelta = afk.volver(db, com_id, autor.userId)
            if vuelta is not None:
                ausencia, quienes = vuelta
                await enviar(event.sub_client, msg.chatId, textos.afk_vuelta(
                    textos.nombre(autor.nickname), escribir_duracion(time.time() - ausencia.desde),
                    [textos.nombre(q) for q in quienes]))
        for user_id in menciones_de(msg):
            ausencia = afk.ausencia(db, com_id, user_id)
            if ausencia is None or user_id == autor.userId:
                continue
            afk.apuntar_mencion(db, com_id, user_id, autor.nickname)
            #una vez por minuto como mucho por persona y chat, para no repetirlo en cada mensaje
            if limite_afk.permitir(msg.chatId, user_id):
                conocido = db.usuario(com_id, user_id)
                motivo = f": {ausencia.motivo}" if ausencia.motivo else ""
                await enviar(event.sub_client, msg.chatId, textos.AFK_AVISO.format(
                    nombre=textos.nombre(conocido.nickname if conocido else None),
                    hace=escribir_duracion(time.time() - ausencia.desde), motivo=motivo))

    def menciones_de(msg) -> list[str]:
        """A quién se refiere el mensaje: los mencionados o, si no menciona a nadie, el autor del
        mensaje al que responde (así !perfil o !abrazar valen respondiendo a alguien)."""
        menciones = list(msg.mentionUserIds or [])
        if menciones:
            return menciones
        respondido = msg.replyMessage if isinstance(msg.replyMessage, dict) else {}
        autor = (respondido.get("author") or {}).get("uid") or respondido.get("uid")
        #si responde a un mensaje de Bigotes o a uno suyo, no cuenta
        if autor and autor not in (client.userId, msg.author.userId):
            return [autor]
        return []

    @client.event(wsEvent.on_text_message)
    async def al_recibir_mensaje(event):
        if debe_ignorar(event):
            return
        await procesar_mensaje(event)
        #los logros se miran al final, cuando ya se ha respondido al mensaje
        await anunciar_logros(event, event.message.chatId, event.message.author)

    async def procesar_mensaje(event):
        msg = event.message
        autor = msg.author
        #cuento todos los mensajes, sean comandos o no
        db.registrar_mensaje(event.comId, autor.userId, autor.nickname)
        resumen.contar_mensaje(db, event.comId, autor.userId, autor.nickname)
        actividad.registrar(msg.chatId, autor.userId)
        comunidades.add(str(event.comId))
        await revisar_nivel(event, autor)
        #lo recuerdo un rato por si lo borran (solo en memoria)
        registro_borrados.guardar(msg.chatId, msg.messageId,
                                  textos.nombre(autor.nickname), msg.content)
        #para que las tarjetas salgan antes: la foto de quien escribe y la de Bigotes se van
        #descargando en segundo plano, y cuando alguien pida !perfil o !top ya están listas
        if ajustes.si("tarjetas"):
            fotos.precargar(getattr(autor, "icon", None))
            asyncio.create_task(precargar_foto_bot(event.sub_client, event.comId))

        await revisar_automod(event, msg, autor)
        await revisar_afk(event, msg, autor, comandos.separar(msg.content))

        #¿es la respuesta a una trivia en marcha?
        partida = trivia.activa(msg.chatId)
        resultado = trivia.responder(msg.chatId, autor.userId, msg.content)
        if partida is not None:
            log.info("Trivia en %s: %s escribió %r (correcta: %s) -> %s", msg.chatId,
                     autor.nickname, msg.content, partida.letra_correcta, resultado)
        if resultado is True:
            if partida.tarea:
                partida.tarea.cancel()
            total = db.sumar_acierto_trivia(event.comId, autor.userId, autor.nickname)
            temporada.sumar(db, event.comId, autor.userId, autor.nickname, "trivia")
            await enviar(event.sub_client, msg.chatId, textos.TRIVIA_ACIERTO.format(
                nombre=textos.nombre(autor.nickname), letra=partida.letra_correcta.upper(),
                respuesta=partida.correcta, total=total))
            return
        if resultado is False:
            #aviso del fallo, para que se sepa que su respuesta contó
            await enviar(event.sub_client, msg.chatId, textos.TRIVIA_FALLO.format(
                nombre=textos.nombre(autor.nickname)), replyId=msg.messageId)
            return

        #¿es un movimiento de una partida o una letra del ahorcado?
        if comandos.separar(msg.content) is None and msg.content:
            respuesta_juego = comandos.mesa.jugar_mensaje(db, partidas, str(event.comId), msg.chatId,
                                                          autor.userId, msg.content, ajustes.si("tarjetas"))
            if respuesta_juego is None:
                respuesta_juego = comandos.casino.jugar_blackjack(db, blackjack, str(event.comId), msg.chatId,
                                                                  autor.userId, autor.nickname, msg.content)
            if respuesta_juego is None:
                respuesta_juego = comandos.juegos.jugar_encadenada(encadenadas, msg.chatId, autor.userId,
                                                                   autor.nickname, msg.content)
            if respuesta_juego is None:
                respuesta_juego = comandos.coleccion.jugar_adivina(db, adivinanzas, msg.chatId, autor.userId,
                                                                   autor.nickname, msg.content)
            if respuesta_juego is None:
                respuesta_juego = comandos.mesa.letra_ahorcado(ahorcados, msg.chatId, autor.nickname, msg.content)
            if respuesta_juego is not None:
                await contestar(event.sub_client, msg.chatId, respuesta_juego)
                return

        #solo los comandos que existen gastan el límite anti-spam
        separado = comandos.separar(msg.content)
        if separado is None:
            #si mencionan a Bigotes (y su IA está encendida), contesta
            if client.userId in (msg.mentionUserIds or []) and ajustes.si("ia") and msg.content:
                limite_comandos.espera = ajustes.numero("espera")
                if not limite_comandos.permitir(msg.chatId, autor.userId):
                    return
                pregunta = ia_mod.limpiar_pregunta(msg.content, "Bigotes")
                if pregunta:
                    await escribiendo(event.comId, msg.chatId)
                    texto = await comandos.utilidades.charlar(
                        db, ajustes, cerebro, str(event.comId), msg.chatId, autor.userId, autor.nickname,
                        pregunta)
                    if texto:
                        await enviar(event.sub_client, msg.chatId, texto, replyId=msg.messageId)
            return
        if separado[0] not in comandos.COMANDOS:
            texto_tag = tags.obtener(db, str(event.comId), separado[0])
            if texto_tag and limite_comandos.permitir(msg.chatId, autor.userId):
                #lo que escribió el staff va tal cual (solo centrado)
                await enviar(event.sub_client, msg.chatId, texto_tag, destacando=False)
            return
        #anti-spam: si el usuario acaba de usar un comando en este chat, no le contesto
        limite_comandos.espera = ajustes.numero("espera")
        if not limite_comandos.permitir(msg.chatId, autor.userId):
            return
        staff = es_staff(autor, config)
        #si el mensaje no trae el rol del autor, lo miro en su perfil (solo para comandos de staff)
        cmd = comandos.COMANDOS[separado[0]]
        if not staff and autor.role is None and (cmd.solo_staff or cmd.mira_staff):
            try:
                perfil = await event.sub_client.get_user_info(autor.userId)
                staff = es_staff(perfil, config)
            except Exception as error:
                log.warning("No pude ver el rol de %s: %s", autor.userId, error)
        ctx = comandos.Contexto(
            args=[],
            autor_id=autor.userId,
            autor_nick=autor.nickname,
            com_id=str(event.comId),
            db=db,
            es_staff=staff,
            menciones=menciones_de(msg),
            bot_id=client.userId,
            encendido_desde=estado["encendido_desde"],
            comandos_respondidos=estado["comandos_respondidos"],
            chat_id=msg.chatId,
            borrados=registro_borrados,
            trivia=trivia,
            encuestas=encuestas,
            sub_client=event.sub_client,
            tarjetas=ajustes.si("tarjetas"),
            ajustes=ajustes,
            propuestas=propuestas,
            partidas=partidas,
            ahorcados=ahorcados,
            blackjack=blackjack,
            encadenadas=encadenadas,
            adivinanzas=adivinanzas,
            ia=cerebro,
            actividad=actividad,
            cliente=client,
            apagar=apagar,
        )
        #para los comandos que escriben en otro chat (como !unete, que saluda al entrar)
        ctx.enviar_a = lambda chat_id, texto, menciones=None: enviar(
            event.sub_client, chat_id, texto, mentionUserIds=menciones or None)
        ctx.respondido = respondido_de(msg)
        #para firmar las tarjetas con la foto de Bigotes (solo en los comandos que dibujan una)
        con_tarjeta = ajustes.si("tarjetas") and (separado[0] in COMANDOS_CON_TARJETA or separado[0].startswith("top"))
        if con_tarjeta or separado[0] in COMANDOS_LENTOS:
            await escribiendo(event.comId, msg.chatId)
        if con_tarjeta:
            ctx.foto_bot = await foto_del_bot(event.sub_client, event.comId)
        #"!perfil Alex": el nick sin mención se busca y cuenta como si se le hubiera mencionado
        contenido = msg.content
        if cmd.persona and not ctx.menciones:
            encontrado = await personas.resolver(db, event.sub_client, event.comId, contenido)
            if encontrado is not None:
                contenido, user_id = encontrado
                ctx.menciones = [user_id]
        #comandos como !perfil necesitan el nivel y la reputación de AltAmino
        if comandos.COMANDOS[separado[0]].perfil_nativo:
            objetivo = comandos.objetivo_perfil(ctx.menciones, autor.userId)
            if objetivo != client.userId:
                ctx.perfil_nativo = await consultar_perfil(event.sub_client, objetivo)
        respuesta = comandos.responder(contenido, ctx)
        #los comandos que preguntan a AltAmino (como !top) hay que esperarlos
        if inspect.isawaitable(respuesta):
            respuesta = await respuesta
        if not respuesta:
            return
        estado["comandos_respondidos"] += 1
        await contestar(event.sub_client, msg.chatId, respuesta, msg.messageId)
        #si el comando ha empezado una trivia, programo el final por tiempo
        partida = trivia.activa(msg.chatId)
        if partida is not None and partida.tarea is None:
            partida.tarea = asyncio.create_task(fin_trivia(event.sub_client, msg.chatId, partida))
        #igual con las encuestas: se cierran solas al acabar el tiempo
        encuesta = encuestas.activa(msg.chatId)
        if encuesta is not None and encuesta.tarea is None:
            encuesta.tarea = asyncio.create_task(fin_encuesta(event.sub_client, msg.chatId, encuesta))

    async def fin_encuesta(sub_client, chat_id: str, encuesta) -> None:
        await asyncio.sleep(DURACION_ENCUESTA)
        if encuestas.cerrar(chat_id, encuesta, cancelar_tarea=False):
            await enviar(sub_client, chat_id, textos.resultados(
                encuesta.pregunta, encuesta.opciones, encuesta.recuento(), final=True))

    async def fin_trivia(sub_client, chat_id: str, partida) -> None:
        await asyncio.sleep(TIEMPO_TRIVIA)
        if trivia.terminar(chat_id, partida):
            await enviar(sub_client, chat_id, textos.TRIVIA_TIEMPO.format(
                letra=partida.letra_correcta.upper(), respuesta=partida.correcta))

    def al_borrarse(por_moderacion: bool):
        async def manejador(event):
            if config.comunidad_id and str(event.comId) != str(config.comunidad_id):
                return
            msg = event.message
            message_id = msg.messageId or (msg.data or {}).get("deletedMessageId")
            encontrado = registro_borrados.marcar_borrado(msg.chatId, message_id, por_moderacion)
            #para depurar !borrados: qué ID llega y si coincide con un mensaje que vi
            log.info("Borrado en %s: tipo %s, id %s, lo tenía guardado: %s, campos: %s",
                     msg.chatId, msg.type, message_id, encontrado, sorted((msg.data or {}).keys()))
        return manejador

    #AltAmino ahora mismo no manda estos avisos (los borrados se buscan en el historial al pedir
    #!borrados), pero si algún día los manda, el bot los aprovecha
    for tipo_evento, por_moderacion in EVENTOS_BORRADO.items():
        client.event(tipo_evento)(al_borrarse(por_moderacion))

    @client.event(wsEvent.on_group_member_join)
    async def al_entrar_alguien(event):
        if debe_ignorar(event):
            return
        if not limite_bienvenidas.permitir(event.message.chatId, event.message.author.userId):
            return
        texto = await bienvenidas_mod.mensaje(db, ajustes, event.sub_client, event.comId,
                                              event.message.author.nickname, en_muro=False)
        await enviar(event.sub_client, event.message.chatId, texto)

    avisos_vistos: set[str] = set()

    def apuntar_aviso(tipo: str):
        async def manejador(event):
            if tipo not in avisos_vistos:
                avisos_vistos.add(tipo)
                log.info("AltAmino manda avisos de tipo %s (comunidad %s)", tipo, event.comId)
        return manejador

    for _tipo in AVISOS_A_DESCUBRIR:
        client.event(_tipo)(apuntar_aviso(_tipo))

    @client.event(wsEvent.on_chat_invite)
    async def al_ser_invitado(event):
        """Si alguien invita a Bigotes a un chat desde la app, entra solo y saluda: en chats
        privados, de grupo o públicos de su comunidad (los privados no cuentan para el máximo)."""
        aviso = event.payload
        chat_id = aviso.chatId
        if not chat_id or event.sub_client is None:
            return
        if config.comunidad_id and str(event.comId) != str(config.comunidad_id):
            return
        quien = aviso.nickname or aviso.author.nickname
        fallo, titulo, tipo = await comandos.comunidad.entrar_en_chat(
            event.sub_client, event.comId, chat_id, comandos.comunidad.TIPOS_INVITACION)
        if fallo:
            log.info("Invitación al chat «%s» sin aceptar: %s", titulo, fallo)
            return
        if tipo == comandos.comunidad.CHAT_PRIVADO:
            log.info("Chat privado nuevo con %s", textos.nombre(quien) if quien else "alguien")
            saludo = textos.SALUDO_PRIVADO.format(nombre=f", {textos.nombre(quien)}" if quien else "")
        elif tipo == comandos.comunidad.CHAT_GRUPO:
            log.info("Me invitaron al grupo privado «%s»%s", titulo, f" ({textos.nombre(quien)})" if quien else "")
            gracias = textos.GRACIAS_GRUPO.format(nombre=textos.nombre(quien)) if quien else ""
            saludo = textos.SALUDO_GRUPO.format(gracias=gracias)
        else:
            log.info("Me invitaron al chat público «%s» y he entrado", titulo)
            saludo = (textos.SALUDO_INVITADO.format(nombre=textos.nombre(quien)) if quien
                      else textos.SALUDO_INVITADO_SIN_NOMBRE)
        await enviar(event.sub_client, chat_id, saludo)

    @client.event(wsEvent.on_group_member_leave)
    async def al_salir_alguien(event):
        if not ajustes.si("despedida") or debe_ignorar(event):
            return
        if not limite_despedidas.permitir(event.message.chatId, event.message.author.userId):
            return
        nombre = textos.nombre(event.message.author.nickname)
        await enviar(event.sub_client, event.message.chatId, textos.DESPEDIDA.format(nombre=nombre))

    @client.error_handler()
    async def al_fallar(error, event):
        log.error("%s: %s", type(error).__name__, error)
