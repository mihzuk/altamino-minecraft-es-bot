"""Trivia, ship, 8ball, ruleta, dado, consejos y estado de servidores de Minecraft."""

import asyncio
import random

from bot import textos
from bot.amino import fotos
from bot.comandos.base import (
    Contexto,
    Respuesta,
    comando,
    miles,
    nick_y_foto,
)
from bot.dibujo.tarjetas import DatosShip, tarjeta_ship
from bot.sistemas import azar, externo
from bot.sistemas.trivia import LETRAS, TIEMPO


@comando("consejo")
def _consejo(ctx: Contexto) -> str:
    return textos.TITULO_CONSEJO + "\n" + random.choice(textos.CONSEJOS)


@comando("dado")
def _dado(ctx: Contexto) -> str:
    return textos.DADO.format(numero=random.randint(1, 6))


@comando("creeper")
def _creeper(ctx: Contexto) -> str:
    return textos.CREEPER


@comando("trivia")
def _trivia(ctx: Contexto) -> str:
    partida = ctx.trivia.empezar(ctx.chat_id)
    if partida is None:
        return textos.TRIVIA_EN_MARCHA
    opciones = [(LETRAS[i].upper(), texto) for i, texto in enumerate(partida.opciones)]
    return textos.trivia_pregunta(partida.pregunta, opciones, TIEMPO)


#juegos rápidos
@comando("8ball")
def _bola_magica(ctx: Contexto) -> str:
    if not ctx.args:
        return textos.BOLA_FORMATO
    return textos.bola_magica(" ".join(ctx.args), azar.bola_magica())


@comando("ruleta")
def _ruleta(ctx: Contexto) -> str:
    return textos.ruleta(textos.nombre(ctx.autor_nick), azar.ruleta())


@comando("ship")
async def _ship(ctx: Contexto):
    #con dos menciones, esa pareja; con una, quien escribe y el mencionado
    if len(ctx.menciones) >= 2:
        id_a, id_b = ctx.menciones[0], ctx.menciones[1]
    elif len(ctx.menciones) == 1:
        id_a, id_b = ctx.autor_id, ctx.menciones[0]
    else:
        return textos.SHIP_FORMATO
    if id_a == id_b:
        return textos.SHIP_MISMO
    (nick_a, foto_a), (nick_b, foto_b) = await asyncio.gather(
        nick_y_foto(ctx, id_a), nick_y_foto(ctx, id_b))
    if id_a == ctx.autor_id:
        nick_a = ctx.autor_nick or nick_a
    nombre_a, nombre_b = textos.nombre(nick_a), textos.nombre(nick_b)
    porcentaje = azar.compatibilidad(id_a, id_b)
    #con Bigotes la cosa está clara
    if ctx.bot_id in (id_a, id_b):
        porcentaje = 100
    pareja = azar.nombre_pareja(nombre_a, nombre_b)
    frase = textos.SHIP_BIGOTES if porcentaje == 100 and ctx.bot_id in (id_a, id_b) \
        else azar.frase_ship(porcentaje)
    texto = textos.ship(nombre_a, nombre_b, porcentaje, azar.barra(porcentaje), pareja, frase)
    if not ctx.tarjetas:
        return texto
    try:
        foto_a, foto_b, logo = await fotos.descargar_varias([foto_a, foto_b, ctx.foto_bot])
        imagen = await asyncio.to_thread(tarjeta_ship, DatosShip(
            nombre_a, nombre_b, porcentaje, pareja, frase, foto_a, foto_b), logo)
    except Exception:
        return texto
    return Respuesta(textos.PIE_SHIP.format(a=nombre_a, b=nombre_b, porcentaje=porcentaje),
                     imagen=imagen, respaldo=texto)


#servicios de fuera
@comando("server")
async def _server(ctx: Contexto) -> str:
    direccion = externo.leer_direccion(ctx.args[0]) if ctx.args else None
    if direccion is None:
        return textos.SERVER_FORMATO
    try:
        estado = await externo.estado_servidor(direccion)
    except Exception:
        return textos.SERVER_ERROR
    if not estado.encendido:
        return textos.SERVER_APAGADO.format(direccion=direccion)
    filas = [("Jugadores", f"{miles(estado.jugadores)} de {miles(estado.maximo)}")]
    if estado.version:
        filas.append(("Versión", estado.version))
    if estado.motd:
        filas.append(("Mensaje", estado.motd))
    return textos.servidor(direccion, filas)
