"""Encuestas, sorteos y recordatorios."""

import time

from bot import (
    textos,
)
from bot.comandos.base import (
    Contexto,
    Respuesta,
    comando,
)
from bot.encuestas import DURACION as DURACION_ENCUESTA
from bot.encuestas import separar_encuesta
from bot.sorteos import leer_sorteo, resolver
from bot.tiempo import escribir_duracion, leer_duracion


@comando("encuesta")
def _encuesta(ctx: Contexto) -> str:
    separada = separar_encuesta(" ".join(ctx.args))
    if separada is None:
        return textos.ENCUESTA_FORMATO
    pregunta, opciones = separada
    encuesta = ctx.encuestas.crear(ctx.chat_id, pregunta, opciones, ctx.autor_id)
    if encuesta is None:
        return textos.ENCUESTA_EN_MARCHA
    return textos.encuesta(textos.nombre(ctx.autor_nick), pregunta, opciones, DURACION_ENCUESTA // 60)


@comando("votar")
def _votar(ctx: Contexto) -> str:
    encuesta = ctx.encuestas.activa(ctx.chat_id) if ctx.encuestas else None
    if encuesta is None:
        return textos.ENCUESTA_NINGUNA
    opcion = ctx.encuestas.votar(ctx.chat_id, ctx.autor_id, " ".join(ctx.args))
    if opcion is None:
        return textos.VOTO_NO_VALIDO.format(maximo=len(encuesta.opciones))
    return textos.VOTO_APUNTADO.format(opcion=encuesta.opciones[opcion])


@comando("resultados")
def _resultados(ctx: Contexto) -> str:
    encuesta = ctx.encuestas.activa(ctx.chat_id) if ctx.encuestas else None
    if encuesta is None:
        return textos.ENCUESTA_NINGUNA
    return textos.resultados(encuesta.pregunta, encuesta.opciones, encuesta.recuento(), final=False)


@comando("cerrar", mira_staff=True)
def _cerrar(ctx: Contexto) -> str:
    encuesta = ctx.encuestas.activa(ctx.chat_id) if ctx.encuestas else None
    if encuesta is None:
        return textos.ENCUESTA_NINGUNA
    #solo quien la creó o el staff
    if ctx.autor_id != encuesta.autor_id and not ctx.es_staff:
        return textos.CERRAR_SIN_PERMISO
    ctx.encuestas.cerrar(ctx.chat_id, encuesta)
    return textos.resultados(encuesta.pregunta, encuesta.opciones, encuesta.recuento(), final=True)


@comando("sorteo", mira_staff=True)
def _sorteo(ctx: Contexto) -> str:
    abierto = ctx.db.sorteo_abierto(ctx.com_id, ctx.chat_id)
    #sin nada más: cómo va el sorteo de este chat
    if not ctx.args:
        if abierto is None:
            return textos.SORTEO_FORMATO if ctx.es_staff else textos.SORTEO_NINGUNO
        return textos.sorteo_estado(
            abierto.premio, len(ctx.db.participantes(abierto.id)), abierto.ganadores,
            escribir_duracion(abierto.termina - time.time()))
    #abrir uno nuevo es cosa del staff
    if not ctx.es_staff:
        return textos.SOLO_STAFF
    if abierto is not None:
        return textos.SORTEO_EN_MARCHA
    pedido = leer_sorteo(ctx.args)
    if pedido is None:
        return textos.SORTEO_FORMATO
    ctx.db.crear_sorteo(ctx.com_id, ctx.chat_id, pedido.premio, ctx.autor_id, pedido.ganadores,
                        int(time.time() + pedido.segundos))
    return textos.sorteo_anuncio(pedido.premio, pedido.ganadores, escribir_duracion(pedido.segundos))


@comando("participar")
def _participar(ctx: Contexto) -> str:
    abierto = ctx.db.sorteo_abierto(ctx.com_id, ctx.chat_id)
    if abierto is None:
        return textos.SORTEO_NINGUNO
    nuevo = ctx.db.participar(abierto.id, ctx.autor_id, ctx.autor_nick)
    total = len(ctx.db.participantes(abierto.id))
    plantilla = textos.PARTICIPAR_OK if nuevo else textos.PARTICIPAR_YA
    return plantilla.format(total=total)


def resultado_sorteo(sorteo, resultado) -> Respuesta:
    """El anuncio de los ganadores, mencionándolos."""
    ganadores, total = resultado
    nombres = [textos.nombre(nick) for _, nick in ganadores]
    return Respuesta(
        textos.sorteo_resultado(sorteo.premio, nombres, total),
        menciones=[user_id for user_id, _ in ganadores],
    )


@comando("sortear", solo_staff=True)
def _sortear(ctx: Contexto):
    abierto = ctx.db.sorteo_abierto(ctx.com_id, ctx.chat_id)
    if abierto is None:
        return textos.SORTEO_NINGUNO
    resultado = resolver(ctx.db, abierto)
    if resultado is None:
        return textos.SORTEO_NINGUNO
    return resultado_sorteo(abierto, resultado)


#recordatorios
MAX_RECORDATORIOS = 5
MAX_LARGO_RECORDATORIO = 150


@comando("recordar")
def _recordar(ctx: Contexto) -> str:
    segundos = leer_duracion(ctx.args[0]) if ctx.args else None
    texto = " ".join(ctx.args[1:]).strip()
    if segundos is None or not texto or len(texto) > MAX_LARGO_RECORDATORIO:
        return textos.RECORDAR_FORMATO
    if len(ctx.db.recordatorios_pendientes(ctx.com_id, ctx.autor_id)) >= MAX_RECORDATORIOS:
        return textos.RECORDAR_LIMITE.format(maximo=MAX_RECORDATORIOS)
    ctx.db.crear_recordatorio(ctx.com_id, ctx.chat_id, ctx.autor_id, ctx.autor_nick, texto,
                              int(time.time() + segundos))
    return textos.RECORDAR_OK.format(cuando=escribir_duracion(segundos))


@comando("recordatorios")
def _recordatorios(ctx: Contexto) -> str:
    pendientes = ctx.db.recordatorios_pendientes(ctx.com_id, ctx.autor_id)
    if not pendientes:
        return textos.RECORDATORIOS_VACIO
    ahora = time.time()
    filas = [(r.texto, "en " + escribir_duracion(r.cuando - ahora)) for r in pendientes]
    return textos.recordatorios(filas)


@comando("olvidar")
def _olvidar(ctx: Contexto) -> str:
    pendientes = ctx.db.recordatorios_pendientes(ctx.com_id, ctx.autor_id)
    #!olvidar 2 quita el segundo de la lista de !recordatorios
    if not ctx.args or not ctx.args[0].isdigit() or not 1 <= int(ctx.args[0]) <= len(pendientes):
        return textos.OLVIDAR_NO
    elegido = pendientes[int(ctx.args[0]) - 1]
    ctx.db.borrar_recordatorio(elegido.id, ctx.autor_id)
    return textos.OLVIDAR_OK.format(texto=elegido.texto)


def aviso_recordatorio(recordatorio) -> Respuesta:
    """El mensaje que se manda cuando toca, mencionando a quien lo pidió."""
    return Respuesta(
        textos.recordatorio(textos.nombre(recordatorio.nickname), recordatorio.texto),
        menciones=[recordatorio.user_id],
    )
