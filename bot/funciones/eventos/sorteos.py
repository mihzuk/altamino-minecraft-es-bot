"""Sorteos: el staff abre uno, la gente se apunta con !participar y Bigotes elige ganadores.

Se guardan en la base de datos, así que un reinicio del bot no los pierde.
"""

import random
from dataclasses import dataclass

from bot.nucleo.db import BaseDeDatos, Sorteo
from bot.nucleo.tiempo import leer_duracion

MAX_GANADORES = 10
MAX_LARGO_PREMIO = 100


@dataclass(frozen=True)
class SorteoPedido:
    segundos: int
    ganadores: int
    premio: str


def leer_sorteo(args: list[str]) -> SorteoPedido | None:
    """["30m", "Un", "rango"] o ["2h", "3", "Tres", "rangos"]. None si el formato no vale."""
    if len(args) < 2:
        return None
    segundos = leer_duracion(args[0])
    if segundos is None:
        return None
    resto = args[1:]
    ganadores = 1
    #si después del tiempo va un número y luego más texto, el número son los ganadores
    if len(resto) >= 2 and resto[0].isdigit():
        ganadores = int(resto[0])
        resto = resto[1:]
    premio = " ".join(resto).strip()
    if not 1 <= ganadores <= MAX_GANADORES or not premio or len(premio) > MAX_LARGO_PREMIO:
        return None
    return SorteoPedido(segundos, ganadores, premio)


def resolver(db: BaseDeDatos, sorteo: Sorteo, azar: random.Random | None = None):
    """Cierra el sorteo y elige a los ganadores al azar.

    Devuelve (ganadores, participantes), o None si ya estaba cerrado.
    Cada ganador es (user_id, nickname).
    """
    if not db.cerrar_sorteo(sorteo.id):
        return None
    apuntados = db.participantes(sorteo.id)
    azar = azar or random.SystemRandom()
    ganadores = azar.sample(apuntados, min(sorteo.ganadores, len(apuntados)))
    return ganadores, len(apuntados)
