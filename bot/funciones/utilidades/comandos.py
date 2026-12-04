"""Utilidades de la comunidad: !bigotes (la IA), !afk, !tag, !cita, !sugerir, !ping, !uptime, !coas y !enlace."""

import logging
import time

from bot import textos, version
from bot.amino import api
from bot.comandos.base import (
    COMANDOS,
    Contexto,
    Respuesta,
    comando,
    duracion,
    nick_de,
    tras_palabras,
)
from bot.funciones.utilidades import afk, citas, ia, sugerencias, tags

log = logging.getLogger(__name__)


@comando("bigotes")
async def _bigotes(ctx: Contexto) -> str | None:
    if ctx.args and ctx.args[0].lower() == "olvidar" and len(ctx.args) == 1:
        if ctx.ia is not None:
            ctx.ia.olvidar(ctx.chat_id)
        return textos.IA_OLVIDADA
    pregunta = ia.limpiar_pregunta(" ".join(ctx.args))
    if not pregunta:
        return textos.IA_USO
    respuesta = await ia.charlar(ctx.db, ctx.ajustes, ctx.ia, ctx.com_id, ctx.chat_id, ctx.autor_id,
                                 ctx.autor_nick, pregunta)
    return respuesta or textos.IA_APAGADA


@comando("version")
def _version(_ctx: Contexto) -> str:
    return textos.VERSION_BIGOTES.format(version=version.VERSION)


def _despierto(ctx: Contexto) -> str:
    return duracion(time.time() - ctx.encendido_desde)


@comando("ping")
async def _ping(ctx: Contexto) -> str:
    """Cuánto tarda AltAmino en contestar a Bigotes (una petición de verdad) y cuánto lleva encendido."""
    milisegundos = None
    if ctx.sub_client is not None and ctx.chat_id:
        inicio = time.perf_counter()
        try:
            await api.datos_chat(ctx.sub_client, ctx.com_id, ctx.chat_id)
            milisegundos = round((time.perf_counter() - inicio) * 1000)
        except Exception as error:
            log.warning("!ping: AltAmino no contestó: %s", error)
    return textos.ping(milisegundos, _despierto(ctx))


@comando("uptime")
def _uptime(ctx: Contexto) -> str:
    return textos.uptime(_despierto(ctx), ctx.comandos_respondidos)


@comando("coas")
async def _coas(ctx: Contexto) -> str:
    """El anfitrión y los coanfitriones del chat."""
    if ctx.sub_client is None or not ctx.chat_id:
        return textos.COAS_ERROR
    try:
        chat = await api.datos_chat(ctx.sub_client, ctx.com_id, ctx.chat_id)
    except Exception as error:
        log.warning("!coas: no pude mirar el chat %s: %s", ctx.chat_id, error)
        return textos.COAS_ERROR
    anfitrion = chat.get("author") or {}
    #AltAmino a veces repite un ID en la lista: cada uno sale una vez
    coanfitriones = [uid for uid in dict.fromkeys((chat.get("extensions") or {}).get("coHost") or [])
                     if uid != anfitrion.get("uid")]
    nicks = [textos.nombre(await nick_de(ctx, uid) or "alguien") for uid in coanfitriones]
    return textos.coas(textos.nombre(anfitrion.get("nickname") or "alguien"), nicks)


#objectType de AltAmino en los enlaces: qué es cada cosa
QUE_ES = {0: "un perfil", 1: "un blog", 2: "una entrada del catálogo", 12: "un chat"}
#y el de las comunidades (altamino.top/c/...)
COMUNIDAD = 16


async def _detalles(ctx: Contexto, tipo: int, objeto: str) -> tuple[str | None, str | None]:
    """El nombre de lo enlazado y de quién es (si se puede leer)."""
    assert ctx.sub_client is not None
    try:
        if tipo == 0:
            return await nick_de(ctx, objeto), None
        if tipo == 1:
            datos = await api.leer_blog(ctx.sub_client, ctx.com_id, objeto)
        elif tipo == 2:
            datos = await api.leer_wiki(ctx.sub_client, ctx.com_id, objeto)
        else:
            datos = await api.datos_chat(ctx.sub_client, ctx.com_id, objeto)
    except Exception as error:
        log.info("!enlace: no pude leer %s %s: %s", tipo, objeto, error)
        return None, None
    datos = datos.get("blog") or datos.get("item") or datos.get("thread") or datos
    autor = (datos.get("author") or {}).get("nickname")
    return datos.get("title") or datos.get("label"), textos.nombre(autor) if autor else None


@comando("enlace")
async def _enlace(ctx: Contexto) -> str:
    """Qué es un enlace de AltAmino: un blog, un chat, un perfil... con su nombre."""
    if not ctx.args or ctx.cliente is None or ctx.sub_client is None:
        return textos.ENLACE_FORMATO
    try:
        info = await api.que_es_enlace(ctx.cliente, ctx.args[0])
    except Exception as error:
        log.info("!enlace: no pude resolver el enlace: %s", error)
        return textos.ENLACE_NO_SE
    comunidad, tipo, objeto = info.get("comId"), info.get("objectType"), info.get("objectId")
    if tipo in (None, COMUNIDAD) and comunidad:
        if str(comunidad) == str(ctx.com_id):
            return textos.ENLACE_ESTA_COMUNIDAD
        return textos.ENLACE_COMUNIDAD.format(comunidad=comunidad)
    if tipo not in QUE_ES or not objeto:
        return textos.ENLACE_NO_SE
    if str(comunidad) != str(ctx.com_id):
        return textos.ENLACE_OTRA_COMUNIDAD.format(comunidad=comunidad)
    nombre, de = await _detalles(ctx, tipo, objeto)
    if tipo == 0:
        return textos.enlace("el perfil de " + textos.nombre(nombre) if nombre else QUE_ES[0], None)
    return textos.enlace(QUE_ES[tipo], nombre, de)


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
