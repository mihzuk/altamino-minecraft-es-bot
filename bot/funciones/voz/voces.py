"""Las voces de Bigotes: un nombre corto en español para cada voz neuronal de edge-tts, con su
tono y su velocidad. La primera es la de Bigotes, la que suena si no se elige otra.

Para añadir una: un nombre sin tildes ni espacios y una voz de edge-tts (edge-tts --list-voices).
"""

import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Voz:
    #la voz de edge-tts (es-MX-JorgeNeural...)
    id: str
    descripcion: str
    #cambios sobre la voz: tono en Hz y velocidad en %, como los entiende edge-tts
    tono: str = "+0Hz"
    velocidad: str = "+0%"


VOCES: dict[str, Voz] = {
    "bigotes": Voz("es-MX-JorgeNeural", "la mía, de gato guardián", tono="+12Hz", velocidad="+5%"),
    "mexicana": Voz("es-MX-DaliaNeural", "mujer de México"),
    "mexicano": Voz("es-MX-JorgeNeural", "hombre de México"),
    "espanola": Voz("es-ES-ElviraNeural", "mujer de España"),
    "espanol": Voz("es-ES-AlvaroNeural", "hombre de España"),
    "colombiana": Voz("es-CO-SalomeNeural", "mujer de Colombia"),
    "colombiano": Voz("es-CO-GonzaloNeural", "hombre de Colombia"),
    "argentina": Voz("es-AR-ElenaNeural", "mujer de Argentina"),
    "argentino": Voz("es-AR-TomasNeural", "hombre de Argentina"),
    "ardilla": Voz("es-MX-DaliaNeural", "aguda y rapidísima", tono="+60Hz", velocidad="+25%"),
    "gigante": Voz("es-ES-AlvaroNeural", "grave y lenta", tono="-35Hz", velocidad="-20%"),
    "robot": Voz("es-US-AlonsoNeural", "monótona de máquina", tono="-10Hz", velocidad="-10%"),
}
POR_DEFECTO = "bigotes"


def buscar(nombre: str) -> str | None:
    """El nombre de la voz si existe (sin importar tildes ni mayúsculas: «Española» vale), o None."""
    limpio = "".join(c for c in unicodedata.normalize("NFD", nombre.lower())
                     if not unicodedata.combining(c))
    return limpio if limpio in VOCES else None
