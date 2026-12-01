"""Coordenadas entre la Superficie y el Nether: en el Nether cada bloque cuenta como 8."""

import math
import re

ESCALA = 8
#el mundo de Minecraft llega a 30 millones de bloques del centro
LIMITE = 30_000_000
_NUMERO = re.compile(r"^[+-]?\d+(?:\.\d+)?$")


def leer(args: list[str]) -> tuple[float, float | None, float] | None:
    """(x, y, z) de "800 64 -240", "800, 64, -240" o "800 -240" (sin altura). None si no vale."""
    partes = [p for p in " ".join(args).replace(",", " ").replace(";", " ").split() if p]
    #"x: 800" o "x=800": me quedo con los números
    partes = [p.lower().lstrip("xyz:=") for p in partes]
    partes = [p for p in partes if p]
    if len(partes) not in (2, 3) or not all(_NUMERO.match(p) for p in partes):
        return None
    numeros = [float(p) for p in partes]
    if any(abs(n) > LIMITE for n in numeros):
        return None
    if len(numeros) == 2:
        return numeros[0], None, numeros[1]
    return numeros[0], numeros[1], numeros[2]


def escribir(numero: float) -> str:
    """800.0 -> "800"; 12.5 -> "12.5"."""
    return str(int(numero)) if numero.is_integer() else f"{numero:.1f}"


def al_nether(x: float, z: float) -> tuple[int, int]:
    return math.floor(x / ESCALA), math.floor(z / ESCALA)


def a_superficie(x: float, z: float) -> tuple[int, int]:
    return math.floor(x * ESCALA), math.floor(z * ESCALA)
