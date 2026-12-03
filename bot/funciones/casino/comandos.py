"""Juegos de azar con esmeraldas: !tragaperras, !rasca, !rueda y !blackjack.

En el blackjack, pedir y plantarse se escriben tal cual en el chat; los recoge
bot/amino/eventos/mensajes.py con jugar_blackjack().
"""

from datetime import datetime, time, timedelta

from bot import datos, textos
from bot.comandos.base import Contexto, comando
from bot.funciones.mesa.partidas import casino
from bot.funciones.mesa.partidas.blackjack import PEDIR, PLANTARSE, GestorBlackjack, Mano, valor
from bot.nucleo import tiempo
from bot.nucleo.tiempo import escribir_duracion


def _apuesta(ctx: Contexto, por_defecto: int | None) -> int | str:
    """La apuesta del comando ya cobrada, o el texto del error."""
    if ctx.args and ctx.args[0].isdigit():
        cantidad = int(ctx.args[0])
    elif por_defecto is not None:
        cantidad = por_defecto
    else:
        return textos.BLACKJACK_FORMATO
    if not casino.APUESTA_MINIMA <= cantidad <= casino.APUESTA_MAXIMA:
        return textos.APUESTA_MALA.format(minimo=casino.APUESTA_MINIMA, maximo=casino.APUESTA_MAXIMA)
    if not ctx.db.cobrar_esmeraldas(ctx.com_id, ctx.autor_id, cantidad):
        return textos.SIN_FONDOS.format(cantidad=cantidad)
    return cantidad


@comando("tragaperras")
def _tragaperras(ctx: Contexto) -> str:
    apuesta = _apuesta(ctx, 10)
    if isinstance(apuesta, str):
        return apuesta
    tirada = casino.tragaperras(apuesta, nombres=datos.cargar("juegos", ctx.tema.carpeta).get("simbolos_tragaperras"))
    if tirada.premio:
        ctx.db.pagar_esmeraldas(ctx.com_id, ctx.autor_id, ctx.autor_nick, tirada.premio)
    return textos.tragaperras(tirada.rodillos, apuesta, tirada.premio, ctx.db.esmeraldas(ctx.com_id, ctx.autor_id),
                              tirada.explota)


@comando("rasca")
def _rasca(ctx: Contexto) -> str:
    if not ctx.db.cobrar_esmeraldas(ctx.com_id, ctx.autor_id, casino.PRECIO_RASCA):
        return textos.SIN_FONDOS.format(cantidad=casino.PRECIO_RASCA)
    premio = casino.rasca()
    if premio:
        ctx.db.pagar_esmeraldas(ctx.com_id, ctx.autor_id, ctx.autor_nick, premio)
    return textos.rasca(premio, ctx.db.esmeraldas(ctx.com_id, ctx.autor_id))


@comando("rueda")
def _rueda(ctx: Contexto) -> str:
    ahora = tiempo.ahora()
    hasta = ctx.db.espera(ctx.com_id, ctx.autor_id, "rueda")
    if hasta > ahora.timestamp():
        return textos.RUEDA_YA.format(cuando=escribir_duracion(hasta - ahora.timestamp()))
    premio = casino.rueda()
    ctx.db.pagar_esmeraldas(ctx.com_id, ctx.autor_id, ctx.autor_nick, premio)
    #se puede volver a girar a partir de medianoche (hora de la comunidad)
    manana = datetime.combine(ahora.date() + timedelta(days=1), time.min, tzinfo=ahora.tzinfo)
    ctx.db.poner_espera(ctx.com_id, ctx.autor_id, "rueda", int(manana.timestamp()))
    return textos.rueda(textos.nombre(ctx.autor_nick), premio, ctx.db.esmeraldas(ctx.com_id, ctx.autor_id))


def _mano(mano: Mano, terminada: bool) -> str:
    return textos.blackjack_mano(mano.jugador, valor(mano.jugador), mano.banca,
                                 valor(mano.banca) if terminada else None, mano.apuesta)


def _final(db, com_id, user_id: str, nick: str | None, mano: Mano, resultado) -> str:
    if resultado.pago:
        db.pagar_esmeraldas(com_id, user_id, nick, resultado.pago)
    return textos.blackjack_final(_mano(mano, True), resultado.final, resultado.pago, db.esmeraldas(com_id, user_id))


@comando("blackjack")
def _blackjack(ctx: Contexto) -> str | None:
    if ctx.blackjack is None:
        return None
    if ctx.blackjack.activa(ctx.chat_id, ctx.autor_id):
        return textos.BLACKJACK_EN_MARCHA
    apuesta = _apuesta(ctx, None)
    if isinstance(apuesta, str):
        return apuesta
    mano, resultado = ctx.blackjack.empezar(ctx.chat_id, ctx.autor_id, apuesta)
    if resultado is not None:
        return _final(ctx.db, ctx.com_id, ctx.autor_id, ctx.autor_nick, mano, resultado)
    return _mano(mano, False)


def jugar_blackjack(db, gestor: GestorBlackjack, com_id, chat_id: str, user_id: str, nick: str | None,
                    texto: str) -> str | None:
    """pedir o plantarse escritos en el chat por quien tiene una mano en marcha. None si no."""
    if gestor.activa(chat_id, user_id) is None:
        return None
    palabra = " ".join((texto or "").lower().split())
    if palabra in PEDIR:
        mano, resultado = gestor.pedir(chat_id, user_id)
    elif palabra in PLANTARSE:
        mano, resultado = gestor.plantarse(chat_id, user_id)
    else:
        return None
    if resultado is None:
        return _mano(mano, False)
    return _final(db, com_id, user_id, nick, mano, resultado)
