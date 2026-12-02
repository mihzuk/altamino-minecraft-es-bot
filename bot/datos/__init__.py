"""Datos del bot (preguntas de trivia, consejos, frases...) en archivos JSON, para ampliarlos
sin tocar el código.

    bot/datos/
    ├── logros.json         lo común a todas las comunidades
    └── temas/
        ├── _plantilla/     cómo crear un tema nuevo: qué archivos lleva y qué va en cada uno
        ├── minecraft/      el tema de Minecraft ES (también sus mobs, jefes y expediciones)
        ├── sonic/
        └── generico/       para comunidades sin un mundo concreto

cargar("trivia", "sonic") lee bot/datos/temas/sonic/trivia.json. Si un tema no tiene ese
archivo, se usa el del tema de siempre (Minecraft) y, si tampoco, el común de bot/datos. Las
pruebas comprueban que cada tema trae todos sus archivos y con el formato correcto.
"""

import json
import os
from functools import cache

CARPETA = os.path.dirname(os.path.abspath(__file__))
CARPETA_TEMAS = os.path.join(CARPETA, "temas")
#el tema de siempre: el de Minecraft ES, y el que rellena lo que a otro tema le falte
TEMA_BASE = "minecraft"


@cache
def cargar(nombre: str, tema: str | None = None):
    """El contenido de <nombre>.json del tema (se lee una sola vez)."""
    return json.loads(texto(nombre + ".json", tema))


@cache
def texto(archivo: str, tema: str | None = None) -> str:
    """Un archivo de datos tal cual (como personalidad.txt): el del tema, el del tema de siempre
    o el común, el primero que exista."""
    for carpeta in (os.path.join(CARPETA_TEMAS, tema or TEMA_BASE),
                    os.path.join(CARPETA_TEMAS, TEMA_BASE), CARPETA):
        ruta = os.path.join(carpeta, archivo)
        if os.path.exists(ruta):
            with open(ruta, encoding="utf-8") as f:
                return f.read()
    raise FileNotFoundError(f"No hay {archivo} en ningún tema ni en bot/datos")


def tiene(tema: str, archivo: str) -> bool:
    """Si el tema trae ese archivo él mismo (sin mirar el de siempre): así sabe Bigotes qué
    funciones hay en cada comunidad (con retos.json, el reto semanal)."""
    return os.path.isfile(os.path.join(CARPETA_TEMAS, tema, archivo))


def temas() -> list[str]:
    """Las carpetas de temas (sin la plantilla ni nada que empiece por _)."""
    return sorted(nombre for nombre in os.listdir(CARPETA_TEMAS)
                  if not nombre.startswith(("_", ".")) and os.path.isdir(os.path.join(CARPETA_TEMAS, nombre)))
