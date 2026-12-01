"""El azar de todo el bot.

Las funciones que tiran dados reciben un generador opcional (azar): las pruebas pasan uno con
semilla para que el resultado sea siempre el mismo. Si no se pasa, se usa este.
"""

import random

#el generador de siempre, para quien no pasa uno propio
GENERADOR = random.Random()


def generador(azar: random.Random | None) -> random.Random:
    """El generador que se pasó o, si no se pasó ninguno, el de siempre."""
    return azar if azar is not None else GENERADOR
