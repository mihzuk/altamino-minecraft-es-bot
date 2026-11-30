"""Datos del bot (preguntas de trivia, consejos, frases...) en archivos JSON de esta carpeta.

Así se amplían sin tocar el código: basta con añadir entradas al JSON que toque. Las pruebas
comprueban que cada archivo tiene el formato correcto.
"""

import json
import os
from functools import cache

CARPETA = os.path.dirname(os.path.abspath(__file__))


@cache
def cargar(nombre: str):
    """El contenido de bot/datos/<nombre>.json (se lee una sola vez)."""
    with open(os.path.join(CARPETA, nombre + ".json"), encoding="utf-8") as archivo:
        return json.load(archivo)
