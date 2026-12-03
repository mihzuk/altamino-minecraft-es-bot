"""Utilidades de la comunidad: !bigotes (la IA), !afk, !tag, !cita y !sugerir."""

import logging

from bot import datos, textos, version
from bot.comandos.base import COMANDOS, Contexto, Respuesta, comando, nick_de, tras_palabras
from bot.funciones.utilidades import afk, citas, ia, sugerencias, tags
from bot.nucleo import temas

log = logging.getLogger(__name__)


async def charlar(db, ajustes, cerebro, com_id: str, chat_id: str, autor_id: str, nick: str | None,
                  pregunta: str) -> str | None:
    """La respuesta de la IA a una pregunta, o el aviso de por qué no. None si la IA está apagada
    (así las menciones no contestan nada)."""
    if cerebro is None or ajustes is None or not ajustes.si("ia"):
        return None
    if not cerebro.disponible:
        return textos.IA_SIN_CLAVE
    limite = int(ajustes.numero("ia-limite"))
    if ia.usos_hoy(db, com_id, autor_id) >= limite:
        return textos.IA_LIMITE_PERSONA.format(limite=limite, nombre=textos.nombre(nick))
    if ia.usos_totales_hoy(db, com_id) >= ia.LIMITE_GLOBAL:
        return textos.IA_LIMITE_GLOBAL
    try:
        tema = temas.de(ajustes)
        personalidad = datos.texto("personalidad.txt", tema.carpeta).strip()
        respuesta = await cerebro.preguntar(chat_id, nick, pregunta, ajustes.valor("ia-modelo"), personalidad)
    except ia.ErrorIA as error:
        log.warning("La IA no contestó: %s", error)
        return textos.IA_SATURADA if error.tipo == "limite" else textos.IA_FALLO
    ia.sumar_uso(db, com_id, autor_id)
    return respuesta


@comando("bigotes")
async def _bigotes(ctx: Contexto) -> str | None:
    if ctx.args and ctx.args[0].lower() == "olvidar" and len(ctx.args) == 1:
        if ctx.ia is not None:
            ctx.ia.olvidar(ctx.chat_id)
        return textos.IA_OLVIDADA
    pregunta = ia.limpiar_pregunta(" ".join(ctx.args))
    if not pregunta:
        return textos.IA_USO
    respuesta = await charlar(ctx.db, ctx.ajustes, ctx.ia, ctx.com_id, ctx.chat_id, ctx.autor_id,
                              ctx.autor_nick, pregunta)
    return respuesta or textos.IA_APAGADA


@comando("version")
def _version(_ctx: Contexto) -> str:
    return textos.VERSION_BIGOTES.format(version=version.VERSION)


@comando("afk")
def _afk(ctx: Contexto) -> str:
    afk.irse(ctx.db, ctx.com_id, ctx.autor_id, " ".join(ctx.args))
    return textos.AFK_OK.format(nombre=textos.nombre(ctx.autor_nick))


#tags: respuestas propias del staff
@comando("tag", mira_staff=True)
def _tag(ctx: Contexto) -> str:
    """!tag crear nombre texto, !tag borrar nombre (staff). !tag nombre enseña uno."""
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion in ("crear", "borrar") and not ctx.es_staff:
        return textos.SOLO_STAFF
    if opcion == "crear":
        if len(ctx.args) < 3:
            return textos.TAG_FORMATO
        nombre = ctx.args[1].lower().lstrip(textos.PREFIJO)
        if not tags.nombre_valido(nombre, COMANDOS):
            return textos.TAG_NOMBRE_MALO
        if not tags.crear(ctx.db, ctx.com_id, nombre, tras_palabras(ctx.texto, 2) or " ".join(ctx.args[2:]),
                          ctx.autor_id):
            return textos.TAG_NO_CREADO.format(maximo=tags.MAX_TAGS)
        return textos.TAG_OK.format(nombre=nombre)
    if opcion == "borrar":
        if len(ctx.args) < 2:
            return textos.TAG_FORMATO
        nombre = ctx.args[1].lower().lstrip(textos.PREFIJO)
        return textos.TAG_BORRADO.format(nombre=nombre) if tags.borrar(ctx.db, ctx.com_id, nombre) \
            else textos.TAG_NO_EXISTE
    if opcion:
        texto = tags.obtener(ctx.db, ctx.com_id, opcion.lstrip(textos.PREFIJO))
        return texto if texto else textos.TAG_NO_EXISTE
    return textos.lista_tags(tags.lista(ctx.db, ctx.com_id))


COMANDOS["tags"] = COMANDOS["tag"]


#citas
@comando("cita", mira_staff=True)
async def _cita(ctx: Contexto) -> str:
    #!cita borrar 3 (staff)
    if ctx.args and ctx.args[0].lower() == "borrar":
        if not ctx.es_staff:
            return textos.SOLO_STAFF
        if len(ctx.args) < 2 or not ctx.args[1].isdigit():
            return textos.CITA_FORMATO
        return textos.CITA_BORRADA if citas.borrar(ctx.db, ctx.com_id, int(ctx.args[1])) else textos.CITA_NO_EXISTE
    #respondiendo a un mensaje: se guarda
    if ctx.respondido:
        citado = ctx.respondido.get("user_id")
        if citado is None or citado == ctx.bot_id:
            return textos.CITA_NO_VALE
        guardada = citas.guardar(ctx.db, ctx.com_id, citado, ctx.respondido.get("nickname"),
                                 ctx.respondido.get("texto") or "", ctx.autor_id)
        if guardada is None:
            return textos.CITA_NO_VALE
        return textos.CITA_GUARDADA.format(numero=guardada.id, nombre=textos.nombre(guardada.nickname))
    #si no, una al azar (de alguien, si se le menciona)
    elegida = citas.al_azar(ctx.db, ctx.com_id, ctx.menciones[0] if ctx.menciones else None)
    if elegida is None:
        return textos.CITAS_VACIO
    nombre = elegida.nickname or await nick_de(ctx, elegida.user_id)
    return textos.cita(elegida.id, elegida.texto, textos.nombre(nombre))


#sugerencias
@comando("sugerir")
async def _sugerir(ctx: Contexto) -> str:
    sugerencia = sugerencias.crear(ctx.db, ctx.com_id, ctx.autor_id, ctx.autor_nick, ctx.chat_id,
                                   " ".join(ctx.args))
    if sugerencia is None:
        return textos.SUGERIR_NO.format(maximo=sugerencias.MAX_PENDIENTES)
    #llega al chat del staff, si lo han elegido con !sugerencias aquí
    chat_staff = sugerencias.chat_del_staff(ctx.db, ctx.com_id)
    if chat_staff and ctx.enviar_a is not None and chat_staff != ctx.chat_id:
        try:
            await ctx.enviar_a(chat_staff, textos.sugerencia_para_staff(
                sugerencia.id, textos.nombre(sugerencia.nickname), sugerencia.texto))
        except Exception as error:
            log.debug("No pude enviar la sugerencia al chat del staff: %s", error)
    return textos.SUGERIR_OK.format(numero=sugerencia.id)


@comando("sugerencias", solo_staff=True)
def _sugerencias(ctx: Contexto) -> str:
    """!sugerencias: las pendientes. !sugerencias aquí: que lleguen a este chat."""
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion in ("aqui", "aquí"):
        sugerencias.poner_chat_del_staff(ctx.db, ctx.com_id, ctx.chat_id)
        return textos.SUGERENCIAS_AQUI
    pendientes = sugerencias.pendientes(ctx.db, ctx.com_id)
    if not pendientes:
        return textos.SUGERENCIAS_VACIO
    return textos.lista_sugerencias([(s.id, textos.nombre(s.nickname), s.texto) for s in pendientes])


@comando("sugerencia", solo_staff=True)
async def _sugerencia(ctx: Contexto):
    """!sugerencia aceptar 3 nota o !sugerencia rechazar 3 nota: avisa a quien la hizo."""
    if len(ctx.args) < 2 or ctx.args[0].lower() not in ("aceptar", "rechazar") or not ctx.args[1].isdigit():
        return textos.SUGERENCIA_FORMATO
    estado = sugerencias.ACEPTADA if ctx.args[0].lower() == "aceptar" else sugerencias.RECHAZADA
    resuelta = sugerencias.resolver(ctx.db, ctx.com_id, int(ctx.args[1]), estado)
    if resuelta is None:
        return textos.SUGERENCIA_NO_EXISTE
    nota = " ".join(ctx.args[2:]).strip()
    aviso = textos.sugerencia_resuelta(resuelta.id, textos.nombre(resuelta.nickname), resuelta.texto,
                                       estado == sugerencias.ACEPTADA, nota)
    #el aviso va al chat donde se hizo la sugerencia, mencionando a quien la hizo
    if ctx.enviar_a is not None and resuelta.chat_id != ctx.chat_id:
        try:
            await ctx.enviar_a(resuelta.chat_id, aviso, [resuelta.user_id])
            return textos.SUGERENCIA_AVISADA.format(numero=resuelta.id)
        except Exception:
            pass
    return Respuesta(aviso, menciones=[resuelta.user_id])
