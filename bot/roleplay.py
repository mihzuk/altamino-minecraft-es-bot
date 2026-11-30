"""Roleplay en texto: abrazos, regalos y demás acciones con toque de Minecraft.

Las frases están en bot/datos/roleplay.json. {de} es quien escribe el comando y {para} la
mención de la otra persona (ya con su @). Cada acción tiene varias frases y se elige una al azar.
"""

from bot import datos

#acciones con otra persona: !abrazar @alguien
_DATOS = datos.cargar("roleplay")
CON_MENCION = {k: (v["descripcion"], v["frases"]) for k, v in _DATOS["con_mencion"].items()}

#acciones de uno mismo: !bailar (!minar y !pescar se guardan para la economía)
SIN_MENCION = {k: (v["descripcion"], v["frases"]) for k, v in _DATOS["sin_mencion"].items()}

#lo que dice Bigotes si le hacen roleplay a él
A_BIGOTES = _DATOS["a_bigotes"]


def comandos() -> list[str]:
    return [*CON_MENCION, *SIN_MENCION]
