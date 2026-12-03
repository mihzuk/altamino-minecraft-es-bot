"""Juegos de azar con esmeraldas: tragaperras, rasca y gana y la rueda diaria.

Los premios están pensados para que, de media, se pierda un poco al jugar (como en cualquier
casino): así las esmeraldas no se multiplican sin control. La rueda diaria es gratis.
"""

import random
from dataclasses import dataclass

from bot.nucleo.aleatorio import generador

#tragaperras: (símbolo, peso, cuántas veces la apuesta paga con tres iguales)
#los símbolos de la tragaperras: (nombre, peso, cuánto pagan tres iguales). Cuentan por su
#puesto: el primero es el mejor y el último, la bomba (tres bombas explotan). Cada tema puede
#ponerles sus nombres ("simbolos_tragaperras" en su juegos.json: Minecraft, diamantes y un creeper)
SIMBOLOS = [
    ("Diamante", 2, 60),
    ("Estrella", 4, 25),
    ("Corona", 6, 12),
    ("Campana", 8, 7),
    ("Cereza", 10, 4),
    ("Bomba", 6, 0),
]
BOMBA = len(SIMBOLOS) - 1
#dos del mejor pagan más que una pareja normal; una pareja de cualquier otra cosa (menos
#bombas) devuelve la apuesta y media
DOS_MEJORES = 4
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
    #si salieron tres bombas (explotan)
    explota: bool = False


def tragaperras(apuesta: int, azar: random.Random | None = None, nombres: list[str] | None = None) -> Tirada:
    """Una tirada. nombres: los de los símbolos en el tema de la comunidad (los mismos que
    SIMBOLOS y en su orden); sin ellos, los de siempre."""
    azar = generador(azar)
    if not nombres or len(nombres) != len(SIMBOLOS):
        nombres = [s[0] for s in SIMBOLOS]
    puestos = azar.choices(range(len(SIMBOLOS)), weights=[s[1] for s in SIMBOLOS], k=3)
    premio = 0
    if puestos[0] == puestos[1] == puestos[2]:
        premio = apuesta * SIMBOLOS[puestos[0]][2]
    elif puestos.count(0) == 2:
        premio = apuesta * DOS_MEJORES
    elif any(puestos.count(p) == 2 for p in range(len(SIMBOLOS)) if p != BOMBA):
        premio = round(apuesta * PAREJA)
    return Tirada([nombres[p] for p in puestos], premio, explota=puestos.count(BOMBA) == 3)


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
    mejor = SIMBOLOS[0][0]
    dos_diamantes = 3 * prob[mejor] ** 2 * (1 - prob[mejor]) * DOS_MEJORES
    parejas = sum(3 * prob[s[0]] ** 2 * (1 - prob[s[0]]) * PAREJA for s in SIMBOLOS
                  if s[0] not in (mejor, SIMBOLOS[BOMBA][0]))
    return tres + dos_diamantes + parejas


def esperanza_rasca() -> float:
    total = sum(w for _, w in PREMIOS_RASCA)
    return sum(p * w for p, w in PREMIOS_RASCA) / total / PRECIO_RASCA
