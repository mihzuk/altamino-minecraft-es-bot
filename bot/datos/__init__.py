"""Datos del bot (preguntas de trivia, consejos, frases...) en archivos JSON de esta carpeta.

Así se amplían sin tocar el código: basta con añadir entradas al JSON que toque. Las pruebas
comprueban que cada archivo tiene el formato correcto. Cada tema puede tener los suyos en su
carpeta (bot/datos/sonic/): lo que no tenga, lo toma de aquí.
"""

import json
import os
from functools import cache

CARPETA = os.path.dirname(os.path.abspath(__file__))


@cache
def cargar(nombre: str, tema: str | None = None):
    """El contenido de bot/datos/<nombre>.json (se lee una sola vez). Con un tema, el de su
    carpeta si lo tiene (bot/datos/sonic/trivia.json); si no, el de siempre."""
    return json.loads(texto(nombre + ".json", tema))


@cache
def texto(archivo: str, tema: str | None = None) -> str:
    """Un archivo de datos tal cual (como personalidad.txt), el del tema si lo tiene."""
    ruta = os.path.join(CARPETA, tema, archivo) if tema else None
    if ruta is None or not os.path.exists(ruta):
        ruta = os.path.join(CARPETA, archivo)
    with open(ruta, encoding="utf-8") as f:
        return f.read()
