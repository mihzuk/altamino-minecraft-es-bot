"""Lógica de los comandos. No depende de la conexión, así que se puede probar sola."""

import random

from bot import textos


def _dado() -> str:
    return textos.DADO.format(numero=random.randint(1, 6))


COMANDOS = {
    "ayuda": lambda: textos.AYUDA,
    "reglas": lambda: textos.REGLAS,
    "consejo": lambda: random.choice(textos.CONSEJOS),
    "dado": _dado,
    "creeper": lambda: textos.CREEPER,
}


def responder(texto: str | None, prefijo: str = "!") -> str | None:
    """Devuelve la respuesta a un comando, o None si el mensaje no es un comando conocido.

    Compara la palabra completa, así "!r" no se confunde con "!reglas".
    """
    if not texto or not texto.startswith(prefijo):
        return None
    partes = texto[len(prefijo):].split(maxsplit=1)
    if not partes:
        return None
    accion = COMANDOS.get(partes[0].lower())
    return accion() if accion else None
