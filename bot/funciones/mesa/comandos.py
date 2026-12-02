"""Juegos de mesa: !reto, !acepto, !rechazo, !rendirse, !tablero, !juegos y el ahorcado.

Los movimientos no son comandos: se escriben tal cual en el chat (un 5 en el tres en raya). Los
recoge bot/amino/eventos/mensajes.py con jugar_mensaje().
"""

from bot import textos
from bot.comandos.base import Contexto, Respuesta, comando, nick_de
from bot.funciones.mesa import partidas as juegos
from bot.funciones.mesa.partidas.ahorcado import GestorAhorcado, es_letra
from bot.funciones.mesa.partidas.base import GestorPartidas, Jugador, Partida

MAX_APUESTA = 10_000


def _con_imagen(partida: Partida, texto_corto: str, texto_completo: str, menciones: list[str],
                con_imagen: bool, privados: dict[str, str] | None = None) -> Respuesta:
    """Si el juego tiene imagen (y las tarjetas están activas), el tablero va como imagen con un
    texto corto; si no, todo en texto."""
    imagen = partida.imagen() if con_imagen else None
    if imagen is None:
        return Respuesta(texto_completo, menciones=menciones, privados=privados or {})
    return Respuesta(texto_corto, menciones=menciones, imagen=imagen, respaldo=texto_completo,
                     privados=privados or {})


def _privados(partida: Partida, jugadores: list[Jugador]) -> dict[str, str]:
    """Lo que cada jugador debe ver en privado (sus fichas o cartas), si el juego lo tiene."""
    privados = {}
    for jugador in jugadores:
        texto = partida.privado(jugador)
        if texto:
            privados[jugador.user_id] = texto
    return privados


def _turno(partida: Partida, con_imagen: bool = True, a_quien: list[Jugador] | None = None) -> Respuesta:
    """El tablero y a quién le toca. En privado, a cada uno de a_quien (por defecto, a quien le toca)
    le llegan sus fichas."""
    actual = partida.jugador_actual
    nombre = textos.nombre(actual.nick)
    completo = textos.turno(partida.nombre, partida.tablero(), nombre, partida.como_mover, partida.apuesta,
                            partida.aviso())
    corto = textos.turno(partida.nombre, "", nombre, partida.como_mover, partida.apuesta, partida.aviso())
    return _con_imagen(partida, corto, completo, [actual.user_id], con_imagen,
                       _privados(partida, a_quien if a_quien is not None else [actual]))


def cerrar(db, com_id, partida: Partida, ganador: Jugador | None, motivo: str = "", con_imagen: bool = False):
    """Reparte la apuesta (todo al ganador, o se devuelve si hay empate) y da el texto final
    (con la imagen del tablero, si el juego la tiene y con_imagen es True)."""
    premio = partida.apuesta * len(partida.jugadores)
    if partida.apuesta:
        if ganador is None:
            for j in partida.jugadores:
                db.pagar_esmeraldas(com_id, j.user_id, j.nick, partida.apuesta)
        else:
            db.pagar_esmeraldas(com_id, ganador.user_id, ganador.nick, premio)
    nombre = textos.nombre(ganador.nick) if ganador else None
    completo = textos.final(partida.nombre, partida.tablero(), nombre, premio, motivo)
    if not con_imagen or partida.imagen() is None:
        return completo
    return _con_imagen(partida, textos.final(partida.nombre, "", nombre, premio, motivo), completo, [], True)


@comando("juegos")
def _juegos(ctx: Contexto) -> str:
    vistos = []
    for clase in juegos.JUEGOS.values():
        if clase not in vistos:
            vistos.append(clase)
    return textos.lista_juegos([(c.clave, c.nombre, c.como_mover) for c in vistos])


@comando("reto")
async def _reto(ctx: Contexto):
    if ctx.partidas is None:
        return None
    if not ctx.args or not ctx.menciones:
        return textos.RETO_FORMATO
    juego = juegos.JUEGOS.get(ctx.args[0].lower())
    if juego is None:
        return textos.RETO_JUEGO_NO
    rival = ctx.menciones[0]
    if rival == ctx.autor_id:
        return textos.RETO_A_TI_MISMO
    if rival == ctx.bot_id:
        return textos.RETO_A_BIGOTES
    if ctx.partidas.ocupado(ctx.chat_id):
        return textos.RETO_OCUPADO
    apuesta = 0
    numeros = [a for a in ctx.args[1:] if a.isdigit()]
    if numeros:
        apuesta = int(numeros[-1])
        if not 1 <= apuesta <= MAX_APUESTA:
            return textos.RETO_APUESTA_MALA
        if ctx.db.esmeraldas(ctx.com_id, ctx.autor_id) < apuesta:
            return textos.RETO_SIN_FONDOS.format(apuesta=apuesta)
    rival_nick = await nick_de(ctx, rival)
    ctx.partidas.retar(ctx.chat_id, juego, Jugador(ctx.autor_id, ctx.autor_nick), Jugador(rival, rival_nick), apuesta)
    return Respuesta(textos.reto(textos.nombre(ctx.autor_nick), textos.nombre(rival_nick), juego.nombre, apuesta),
                     menciones=[rival])


@comando("acepto")
def _acepto(ctx: Contexto):
    if ctx.partidas is None:
        return textos.SIN_RETO
    reto = ctx.partidas.reto(ctx.chat_id)
    if reto is None or reto.retado.user_id != ctx.autor_id:
        return textos.SIN_RETO
    ctx.partidas.quitar_reto(ctx.chat_id)
    #las apuestas se cobran al empezar; si alguno ya no tiene, se devuelve lo cobrado
    if reto.apuesta:
        cobrados: list[Jugador] = []
        for j in (reto.retador, reto.retado):
            if not ctx.db.cobrar_esmeraldas(ctx.com_id, j.user_id, reto.apuesta):
                for ya in cobrados:
                    ctx.db.pagar_esmeraldas(ctx.com_id, ya.user_id, ya.nick, reto.apuesta)
                return textos.RETO_FONDOS_AL_ACEPTAR.format(apuesta=reto.apuesta)
            cobrados.append(j)
    partida = reto.juego([reto.retador, Jugador(ctx.autor_id, ctx.autor_nick or reto.retado.nick)], reto.apuesta)
    partida.com_id = ctx.com_id
    partida.preparar(ctx.db, ctx.com_id)
    ctx.partidas.empezar(ctx.chat_id, partida)
    #al empezar, cada uno recibe sus fichas o cartas (si el juego las tiene)
    return _turno(partida, ctx.tarjetas, partida.jugadores)


@comando("rechazo")
def _rechazo(ctx: Contexto) -> str:
    if ctx.partidas is None:
        return textos.SIN_RETO
    reto = ctx.partidas.reto(ctx.chat_id)
    #lo puede rechazar el retado, o retirarlo el retador
    if reto is None or ctx.autor_id not in (reto.retado.user_id, reto.retador.user_id):
        return textos.SIN_RETO
    ctx.partidas.quitar_reto(ctx.chat_id)
    return textos.RETO_RECHAZADO


@comando("rendirse")
def _rendirse(ctx: Contexto) -> str:
    if ctx.partidas is None:
        return textos.SIN_PARTIDA
    partida = ctx.partidas.partida(ctx.chat_id)
    if partida is None:
        return textos.SIN_PARTIDA
    if not partida.es_de(ctx.autor_id):
        return textos.NO_JUEGAS
    ctx.partidas.terminar(ctx.chat_id)
    ganador = next(j for j in partida.jugadores if j.user_id != ctx.autor_id)
    return cerrar(ctx.db, ctx.com_id, partida, ganador, textos.RENDICION.format(nombre=textos.nombre(ctx.autor_nick)),
                  ctx.tarjetas)


@comando("tablero")
def _tablero(ctx: Contexto):
    partida = ctx.partidas.partida(ctx.chat_id) if ctx.partidas else None
    return _turno(partida, ctx.tarjetas) if partida else textos.SIN_PARTIDA


def jugar_mensaje(db, partidas: GestorPartidas, com_id, chat_id: str, user_id: str, texto: str,
                  con_imagen: bool = False):
    """Un mensaje normal del chat que puede ser un movimiento. None si no lo es."""
    partida = partidas.partida(chat_id)
    if partida is None:
        return None
    jugada = partida.jugar(user_id, texto)
    if jugada is None:
        return None
    if not jugada.valida:
        return jugada.error
    if jugada.terminada:
        partidas.terminar(chat_id)
        return cerrar(db, com_id, partida, jugada.ganador, con_imagen=con_imagen)
    return _turno(partida, con_imagen)


def caducada(db, com_id, partida: Partida) -> str:
    """Quien tenía el turno ha tardado demasiado: pierde."""
    tardon = partida.jugador_actual
    ganador = next(j for j in partida.jugadores if j.user_id != tardon.user_id)
    return cerrar(db, com_id, partida, ganador, textos.CADUCADA.format(nombre=textos.nombre(tardon.nick)))


#ahorcado
@comando("ahorcado")
def _ahorcado(ctx: Contexto) -> str | None:
    if ctx.ahorcados is None:
        return None
    activa = ctx.ahorcados.activa(ctx.chat_id)
    if activa is not None:
        return textos.ahorcado(activa.oculta, activa.vidas, activa.fallos, textos.AHORCADO_EN_MARCHA)
    nueva = ctx.ahorcados.empezar(ctx.chat_id, ctx.tema.carpeta)
    return textos.ahorcado(nueva.oculta, nueva.vidas, nueva.fallos)


@comando("resolver")
def _resolver(ctx: Contexto) -> str:
    if ctx.ahorcados is None:
        return textos.AHORCADO_NINGUNO
    activa = ctx.ahorcados.activa(ctx.chat_id)
    if activa is None:
        return textos.AHORCADO_NINGUNO
    if not ctx.args:
        return textos.RESOLVER_FORMATO
    if activa.resolver(" ".join(ctx.args)):
        ctx.ahorcados.terminar(ctx.chat_id)
        return textos.ahorcado_final(activa.palabra, True, textos.nombre(ctx.autor_nick))
    if activa.vidas <= 0:
        ctx.ahorcados.terminar(ctx.chat_id)
        return textos.ahorcado_final(activa.palabra, False, None)
    return textos.ahorcado(activa.oculta, activa.vidas, activa.fallos, "No es esa.")


def letra_ahorcado(ahorcados: GestorAhorcado, chat_id: str, nick: str | None, texto: str) -> str | None:
    """Un mensaje de una sola letra en un chat con ahorcado. None si no es para el ahorcado."""
    activa = ahorcados.activa(chat_id)
    if activa is None or not es_letra(texto):
        return None
    resultado = activa.letra(texto, nick)
    if activa.resuelta:
        ahorcados.terminar(chat_id)
        return textos.ahorcado_final(activa.palabra, True, textos.nombre(nick))
    if activa.vidas <= 0:
        ahorcados.terminar(chat_id)
        return textos.ahorcado_final(activa.palabra, False, None)
    avisos = {"repetida": "Esa letra ya se probó.", "acierto": "¡Bien!", "fallo": "No está."}
    return textos.ahorcado(activa.oculta, activa.vidas, activa.fallos, avisos[resultado])


