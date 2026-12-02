"""Trivia, ship, 8ball, ruleta, dado, consejos y estado de servidores de Minecraft."""

import asyncio
import random

from bot import datos, textos
from bot.amino import fotos
from bot.comandos.base import (
    Contexto,
    Respuesta,
    comando,
    miles,
    nick_y_foto,
)
from bot.dibujo.tarjetas import DatosShip, tarjeta_ship
from bot.funciones.eventos.encuestas import DURACION as DURACION_ENCUESTA
from bot.funciones.juegos import azar, coordenadas, externo
from bot.funciones.juegos import trivia as trivia_mod
from bot.funciones.juegos.trivia import LETRAS, TIEMPO


@comando("consejo")
def _consejo(ctx: Contexto) -> str:
    return textos.TITULO_CONSEJO + "\n" + random.choice(datos.cargar("consejos", ctx.tema.carpeta)["consejos"])


@comando("dado")
def _dado(ctx: Contexto) -> str:
    return textos.DADO.format(numero=random.randint(1, 6))


@comando("creeper", mundo="minecraft")
def _creeper(ctx: Contexto) -> str:
    return textos.CREEPER


@comando("trivia")
def _trivia(ctx: Contexto) -> str | None:
    #!trivia mobs: una pregunta de esa categoría
    categoria = ctx.args[0].lower() if ctx.args else None
    del_tema = trivia_mod.categorias(ctx.tema.carpeta)
    if categoria is not None and categoria not in del_tema:
        return textos.TRIVIA_CATEGORIAS.format(categorias=", ".join(sorted(c for c in del_tema if c != "general")))
    if ctx.trivia is None:
        return None
    partida = ctx.trivia.empezar(ctx.chat_id, categoria, ctx.tema.carpeta)
    if partida is None:
        return textos.TRIVIA_EN_MARCHA
    opciones = [(LETRAS[i].upper(), texto) for i, texto in enumerate(partida.opciones)]
    return textos.trivia_pregunta(partida.pregunta, opciones, TIEMPO, ctx.tema.nombre)


#juegos rápidos
@comando("8ball")
def _bola_magica(ctx: Contexto) -> str:
    if not ctx.args:
        return textos.BOLA_FORMATO
    return textos.bola_magica(" ".join(ctx.args), azar.bola_magica(ctx.tema.carpeta))


@comando("ruleta")
def _ruleta(ctx: Contexto) -> str:
    return textos.ruleta(textos.nombre(ctx.autor_nick), azar.ruleta(ctx.tema.carpeta))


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
        else azar.frase_ship(porcentaje, ctx.tema.carpeta)
    texto = textos.ship(nombre_a, nombre_b, porcentaje, azar.barra(porcentaje), pareja, frase)
    if not ctx.tarjetas:
        return texto
    try:
        imagen_a, imagen_b, logo = await fotos.descargar_varias([foto_a, foto_b, ctx.foto_bot])
        imagen = await asyncio.to_thread(tarjeta_ship, DatosShip(
            nombre_a, nombre_b, porcentaje, pareja, frase, imagen_a, imagen_b, ctx.tema.clave), logo)
    except Exception:
        return texto
    return Respuesta(textos.PIE_SHIP.format(a=nombre_a, b=nombre_b, porcentaje=porcentaje),
                     imagen=imagen, respaldo=texto)


#servicios de fuera
@comando("server", mundo="minecraft")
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


@comando("wiki", mundo="minecraft")
async def _wiki(ctx: Contexto) -> str:
    termino = " ".join(ctx.args).strip()
    if not termino:
        return textos.WIKI_FORMATO
    try:
        articulo = await externo.buscar_wiki(termino)
    except Exception:
        return textos.WIKI_ERROR
    if articulo is None:
        return textos.WIKI_NADA.format(termino=termino[:60])
    return textos.articulo_wiki(articulo.titulo, articulo.resumen, articulo.enlace)


def _convertir(ctx: Contexto, hacia_nether: bool) -> str:
    leidas = coordenadas.leer(ctx.args)
    if leidas is None:
        return textos.NETHER_FORMATO if hacia_nether else textos.SUPERFICIE_FORMATO
    x, y, z = leidas
    nx, nz = coordenadas.al_nether(x, z) if hacia_nether else coordenadas.a_superficie(x, z)
    altura = None if y is None else coordenadas.escribir(y)
    origen = (coordenadas.escribir(x), altura, coordenadas.escribir(z))
    destino = (str(nx), altura, str(nz))
    return textos.coordenadas_convertidas(hacia_nether, origen, destino)


@comando("nether", mundo="minecraft")
def _nether(ctx: Contexto) -> str:
    return _convertir(ctx, hacia_nether=True)


@comando("superficie", mundo="minecraft")
def _superficie(ctx: Contexto) -> str:
    return _convertir(ctx, hacia_nether=False)


#juegos de chat
@comando("queprefieres")
def _que_prefieres(ctx: Contexto) -> str | None:
    """Un dilema de Minecraft como encuesta de dos opciones (se vota con !votar 1 o 2)."""
    if ctx.encuestas is None:
        return None
    opciones = random.choice(datos.cargar("dilemas", ctx.tema.carpeta)["dilemas"])
    encuesta = ctx.encuestas.crear(ctx.chat_id, "¿Qué prefieres?", opciones, ctx.autor_id)
    if encuesta is None:
        return textos.ENCUESTA_EN_MARCHA
    return textos.encuesta(textos.nombre(ctx.autor_nick), "¿Qué prefieres?", opciones, DURACION_ENCUESTA // 60)


@comando("encadenada")
def _encadenada(ctx: Contexto) -> str | None:
    if ctx.encadenadas is None:
        return None
    activa = ctx.encadenadas.activa(ctx.chat_id)
    if activa is not None:
        return textos.encadenada_turno(activa.palabra, activa.letra, None)
    nueva = ctx.encadenadas.empezar(ctx.chat_id, ctx.com_id)
    return textos.encadenada_inicio(nueva.palabra, nueva.letra)


def jugar_encadenada(gestor, chat_id: str, user_id: str, nick: str | None, texto: str) -> str | None:
    """Una palabra escrita en el chat durante una palabra encadenada. None si no cuenta."""
    activa = gestor.activa(chat_id)
    if activa is None:
        return None
    resultado = activa.intentar(user_id, nick, texto)
    if resultado is None:
        return None
    if resultado == "repetida":
        return textos.ENCADENADA_REPETIDA
    if resultado == "mismo":
        return textos.ENCADENADA_MISMO
    return textos.encadenada_turno(activa.palabra, activa.letra, textos.nombre(nick))


def fin_encadenada(partida) -> str:
    return textos.encadenada_final(textos.nombre(partida.ultimo_nick) if partida.ultimo_nick else None,
                                   len(partida.usadas) - 1)
