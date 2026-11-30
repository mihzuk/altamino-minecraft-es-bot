"""Juegos rápidos: la bola mágica (!8ball), la compatibilidad (!ship) y la ruleta (!ruleta)."""

import hashlib
import random

from bot import datos

#!8ball: lo que contesta la bola mágica de Bigotes
_DATOS = datos.cargar("juegos")
RESPUESTAS_8BALL = _DATOS["respuestas_8ball"]

#!ruleta: (premio, peso). Cuanto más peso, más fácil que salga
PREMIOS_RULETA = [(p["premio"], p["peso"]) for p in _DATOS["premios_ruleta"]]

#!ship: frase según el porcentaje (desde cuánto)
FRASES_SHIP = [(f["desde"], f["frase"]) for f in _DATOS["frases_ship"]]


def bola_magica() -> str:
    return random.choice(RESPUESTAS_8BALL)


def ruleta() -> str:
    premios, pesos = zip(*PREMIOS_RULETA, strict=True)
    return random.choices(premios, weights=pesos)[0]


def compatibilidad(id_a: str, id_b: str) -> int:
    """De 0 a 100, siempre igual para la misma pareja (da igual el orden).

    Así no se puede repetir hasta que salga 100.
    """
    pareja = "|".join(sorted((id_a, id_b)))
    resumen = hashlib.sha256(pareja.encode()).digest()
    return int.from_bytes(resumen[:4], "big") % 101


def frase_ship(porcentaje: int) -> str:
    for desde, frase in FRASES_SHIP:
        if porcentaje >= desde:
            return frase
    return FRASES_SHIP[-1][1]


def nombre_pareja(a: str, b: str) -> str:
    """Mezcla los dos nombres: la primera mitad del primero y la segunda del segundo."""
    a, b = a.strip(), b.strip()
    if not a or not b:
        return a or b
    return a[: max(1, (len(a) + 1) // 2)] + b[len(b) // 2:]


def barra(porcentaje: int, largo: int = 10) -> str:
    """Una barra de texto: ■■■■■■□□□□"""
    llenos = round(porcentaje / 100 * largo)
    return "■" * llenos + "□" * (largo - llenos)
