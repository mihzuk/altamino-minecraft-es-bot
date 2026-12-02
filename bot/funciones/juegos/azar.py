"""Juegos rápidos: la bola mágica (!8ball), la compatibilidad (!ship) y la ruleta (!ruleta)."""

import hashlib
import random

from bot import datos

#las frases están en juegos.json de cada tema (bot/datos/temas/<tema>/juegos.json):
#respuestas_8ball (la bola mágica), premios_ruleta ({premio, peso}: cuanto más peso, más fácil
#que salga) y frases_ship ({desde, frase}: según el porcentaje)


def _datos(carpeta: str | None):
    return datos.cargar("juegos", carpeta)


def bola_magica(carpeta: str | None = None) -> str:
    return random.choice(_datos(carpeta)["respuestas_8ball"])


def ruleta(carpeta: str | None = None) -> str:
    premios = _datos(carpeta)["premios_ruleta"]
    return random.choices([p["premio"] for p in premios], weights=[p["peso"] for p in premios])[0]


def compatibilidad(id_a: str, id_b: str) -> int:
    """De 0 a 100, siempre igual para la misma pareja (da igual el orden).

    Así no se puede repetir hasta que salga 100.
    """
    pareja = "|".join(sorted((id_a, id_b)))
    resumen = hashlib.sha256(pareja.encode()).digest()
    return int.from_bytes(resumen[:4], "big") % 101


def frase_ship(porcentaje: int, carpeta: str | None = None) -> str:
    frases = [(f["desde"], f["frase"]) for f in _datos(carpeta)["frases_ship"]]
    for desde, frase in frases:
        if porcentaje >= desde:
            return frase
    return frases[-1][1]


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
