"""Sala de proyección: !proyectar, !poner, !cola, !quitar, !siguiente, !pausa y !reanudar.

Bigotes abre la sala de proyección del chat y pone vídeos de YouTube (música o lo que sea).
Viene apagada: se enciende por comunidad con !config salas si.
"""

from __future__ import annotations

import logging

from bot import textos
from bot.comandos.base import Contexto, comando
from bot.funciones.moderacion.moderacion import puede_cerrar
from bot.funciones.salas import youtube
from bot.funciones.salas.proyeccion import Sala

log = logging.getLogger(__name__)


def _no_disponible(ctx: Contexto) -> str | None:
    """El aviso si la sala no se puede usar aquí, o None si se puede."""
    if ctx.ajustes is None or not ctx.ajustes.si("salas"):
        return textos.SALAS_APAGADAS
    if ctx.salas is None or ctx.cliente is None:
        return textos.SALAS_SIN_CONEXION
    return None


def _sala(ctx: Contexto) -> Sala | None:
    return ctx.salas.de(ctx.chat_id) if ctx.salas is not None else None


async def _sin_permiso(ctx: Contexto) -> str | None:
    """Para abrir una sala, Bigotes tiene que ser anfitrión o coanfitrión del chat. El aviso si no
    lo es, o None si lo es (o si AltAmino no contesta: entonces se intenta igual)."""
    if ctx.sub_client is None:
        return None
    try:
        chat = await ctx.sub_client.get_chat(ctx.chat_id)
    except Exception as error:
        log.warning("No pude mirar si soy anfitrión de %s: %s", ctx.chat_id, error)
        return None
    return None if puede_cerrar(getattr(chat, "data", None) or {}, ctx.bot_id) else textos.SALA_NO_ANFITRION


async def _poner(ctx: Contexto, consulta: str) -> str:
    assert ctx.salas is not None and ctx.cliente is not None
    if _sala(ctx) is None and (aviso := await _sin_permiso(ctx)) is not None:
        return aviso
    video = await youtube.buscar(consulta)
    if video is None:
        return textos.PONER_BUSCANDO_NADA
    try:
        sala = await ctx.salas.abrir(ctx.cliente, ctx.com_id, ctx.chat_id, ctx.autor_id)
        delante = await ctx.salas.poner(ctx.cliente, sala, video, ctx.autor_id)
    except Exception as error:
        log.error("No pude poner un vídeo en la sala de %s: %s", ctx.chat_id, error)
        return textos.SALAS_SIN_CONEXION
    if delante is None:
        return textos.PONER_COLA_LLENA
    if delante == 0:
        return textos.PONER_YA.format(titulo=video.titulo)
    return textos.PONER_EN_COLA.format(titulo=video.titulo, delante=delante)


@comando("proyectar", mira_staff=True)
async def _proyectar(ctx: Contexto) -> str:
    """!proyectar abre la sala; !proyectar canción la abre y la pone; !proyectar cerrar la cierra."""
    if (aviso := _no_disponible(ctx)) is not None:
        return aviso
    assert ctx.salas is not None and ctx.cliente is not None
    if ctx.args and ctx.args[0].lower() == "cerrar":
        sala = _sala(ctx)
        if sala is None:
            return textos.SALA_NO_ABIERTA
        if not ctx.es_staff and ctx.autor_id != sala.abrio:
            return textos.SALA_CERRAR_NO
        try:
            await ctx.salas.cerrar(ctx.cliente, ctx.chat_id)
        except Exception as error:
            log.error("No pude cerrar la sala de %s: %s", ctx.chat_id, error)
        return textos.SALA_CERRADA
    if ctx.args:
        return await _poner(ctx, " ".join(ctx.args))
    if _sala(ctx) is not None:
        return textos.SALA_YA_ABIERTA
    if (aviso := await _sin_permiso(ctx)) is not None:
        return aviso
    try:
        await ctx.salas.abrir(ctx.cliente, ctx.com_id, ctx.chat_id, ctx.autor_id)
    except Exception as error:
        log.error("No pude abrir la sala de %s: %s", ctx.chat_id, error)
        return textos.SALAS_SIN_CONEXION
    return textos.SALA_ABIERTA


@comando("poner")
async def _poner_cmd(ctx: Contexto) -> str:
    if (aviso := _no_disponible(ctx)) is not None:
        return aviso
    consulta = " ".join(ctx.args)
    if not consulta:
        return textos.PONER_USO
    return await _poner(ctx, consulta)


@comando("cola")
def _cola(ctx: Contexto) -> str:
    if (aviso := _no_disponible(ctx)) is not None:
        return aviso
    sala = _sala(ctx)
    if sala is None:
        return textos.SALA_NO_ABIERTA
    actual = sala.actual()
    return textos.cola_sala(actual.titulo if actual else None, not sala.sonando,
                            [v.titulo for v in sala.siguientes()])


@comando("quitar", mira_staff=True)
async def _quitar(ctx: Contexto) -> str:
    """!quitar 2 quita el número 2 de !cola (quien lo puso o el staff)."""
    if (aviso := _no_disponible(ctx)) is not None:
        return aviso
    assert ctx.salas is not None and ctx.cliente is not None
    sala = _sala(ctx)
    if sala is None:
        return textos.SALA_NO_ABIERTA
    if len(ctx.args) != 1 or not ctx.args[0].isdigit():
        return textos.QUITAR_USO
    numero = int(ctx.args[0])
    if not 1 <= numero < len(sala.cola):
        return textos.QUITAR_NO_EXISTE
    if not ctx.es_staff and sala.cola[numero].autor != ctx.autor_id:
        return textos.QUITAR_NO_ES_TUYO
    try:
        quitado = await ctx.salas.quitar(ctx.cliente, sala, numero)
    except Exception as error:
        log.error("No pude quitar un vídeo de la sala de %s: %s", ctx.chat_id, error)
        return textos.SALAS_SIN_CONEXION
    return textos.QUITAR_OK.format(titulo=quitado.video.titulo) if quitado else textos.QUITAR_NO_EXISTE


async def _controlar(ctx: Contexto, accion: str) -> str:
    """!siguiente, !pausa y !reanudar: los tres necesitan una sala abierta."""
    if (aviso := _no_disponible(ctx)) is not None:
        return aviso
    assert ctx.salas is not None and ctx.cliente is not None
    sala = _sala(ctx)
    if sala is None:
        return textos.SALA_NO_ABIERTA
    try:
        if accion == "saltar":
            video = await ctx.salas.saltar(ctx.cliente, sala)
            return textos.SALTAR_OK.format(titulo=video.titulo) if video else textos.SALTAR_NADA
        if accion == "pausa":
            return textos.PAUSA_OK if await ctx.salas.pausar(ctx.cliente, sala) else textos.PAUSA_NADA
        return textos.REANUDAR_OK if await ctx.salas.reanudar(ctx.cliente, sala) else textos.REANUDAR_NADA
    except Exception as error:
        log.error("No pude usar la sala de %s (%s): %s", ctx.chat_id, accion, error)
        return textos.SALAS_SIN_CONEXION


@comando("siguiente")
async def _siguiente(ctx: Contexto) -> str:
    return await _controlar(ctx, "saltar")


@comando("pausa")
async def _pausa(ctx: Contexto) -> str:
    return await _controlar(ctx, "pausa")


@comando("reanudar")
async def _reanudar(ctx: Contexto) -> str:
    return await _controlar(ctx, "reanudar")
