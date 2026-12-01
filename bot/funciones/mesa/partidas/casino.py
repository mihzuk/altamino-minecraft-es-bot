"""Juegos de azar con esmeraldas: tragaperras, rasca y gana y la rueda diaria.

Los premios están pensados para que, de media, se pierda un poco al jugar (como en cualquier
casino): así las esmeraldas no se multiplican sin control. La rueda diaria es gratis.
"""

import random
from dataclasses import dataclass

from bot.nucleo.aleatorio import generador

#tragaperras: (símbolo, peso, cuántas veces la apuesta paga con tres iguales)
SIMBOLOS = [
    ("Diamante", 2, 60),
    ("Esmeralda", 4, 25),
    ("Oro", 6, 12),
    ("Hierro", 8, 7),
    ("Carbón", 10, 4),
    ("Creeper", 6, 0),
]
#dos diamantes pagan más que una pareja normal; una pareja de cualquier otra cosa (menos
#creepers) devuelve la apuesta y media
DOS_DIAMANTES = 4
PAREJA = 1.5

#rasca y gana: precio y premios posibles (esmeraldas, peso); 0 es "sin premio"
PRECIO_RASCA = 20
PREMIOS_RASCA = [(0, 60), (10, 20), (20, 10), (50, 6), (100, 3), (500, 1)]

#rueda diaria (gratis): (premio en esmeraldas, peso)
RUEDA = [(10, 30), (20, 25), (30, 18), (50, 12), (75, 8), (100, 5), (250, 2)]

APUESTA_MINIMA = 5
APUESTA_MAXIMA = 1000


@dataclass(frozen=True)
class Tirada:
    rodillos: list[str]
    #cuántas esmeraldas se devuelven (0 si se pierde la apuesta)
    premio: int


def tragaperras(apuesta: int, azar: random.Random | None = None) -> Tirada:
    azar = generador(azar)
    nombres = [s[0] for s in SIMBOLOS]
    rodillos = azar.choices(nombres, weights=[s[1] for s in SIMBOLOS], k=3)
    premio = 0
    if rodillos[0] == rodillos[1] == rodillos[2]:
        multiplicador = next(s[2] for s in SIMBOLOS if s[0] == rodillos[0])
        premio = apuesta * multiplicador
    elif rodillos.count("Diamante") == 2:
        premio = apuesta * DOS_DIAMANTES
    elif any(rodillos.count(s) == 2 for s in nombres if s != "Creeper"):
        premio = round(apuesta * PAREJA)
    return Tirada(rodillos, premio)


def rasca(azar: random.Random | None = None) -> int:
    azar = generador(azar)
    return azar.choices([p for p, _ in PREMIOS_RASCA], weights=[w for _, w in PREMIOS_RASCA])[0]


def rueda(azar: random.Random | None = None) -> int:
    azar = generador(azar)
    return azar.choices([p for p, _ in RUEDA], weights=[w for _, w in RUEDA])[0]


def esperanza_tragaperras() -> float:
    """Cuánto se recupera de media por cada esmeralda apostada (menos de 1: la casa gana)."""
    total = sum(s[1] for s in SIMBOLOS)
    prob = {s[0]: s[1] / total for s in SIMBOLOS}
    tres = sum(prob[s[0]] ** 3 * s[2] for s in SIMBOLOS)
    dos_diamantes = 3 * prob["Diamante"] ** 2 * (1 - prob["Diamante"]) * DOS_DIAMANTES
    parejas = sum(3 * prob[s[0]] ** 2 * (1 - prob[s[0]]) * PAREJA for s in SIMBOLOS
                  if s[0] not in ("Diamante", "Creeper"))
    return tres + dos_diamantes + parejas


def esperanza_rasca() -> float:
    total = sum(w for _, w in PREMIOS_RASCA)
    return sum(p * w for p, w in PREMIOS_RASCA) / total / PRECIO_RASCA
