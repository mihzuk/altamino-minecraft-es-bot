"""Juegos rápidos: la bola mágica (!8ball), la compatibilidad (!ship) y la ruleta (!ruleta)."""

import hashlib
import random

#!8ball: lo que contesta la bola mágica de Bigotes
RESPUESTAS_8BALL = [
    #sí
    "Sí, tan seguro como que los creepers explotan",
    "Mis bigotes dicen que sí",
    "Sin duda. Lo he visto en un libro encantado",
    "Sí, pero lleva antorchas por si acaso",
    "Todo apunta a que sí, como una brújula al spawn",
    #quizá
    "Pregúntamelo otra vez después de la siesta",
    "La niebla del Nether no me deja verlo bien",
    "Puede ser. Depende de lo que diga el aldeano",
    "Ni sí ni no: miau",
    #no
    "No. Ni con una manzana dorada",
    "Mis bigotes dicen que no",
    "Lo dudo más que encontrar diamantes en la superficie",
    "No, y no me hagas repetirlo, que estoy vigilando",
]

#!ruleta: (premio, peso). Cuanto más peso, más fácil que salga
PREMIOS_RULETA = [
    ("¡un diamante!", 6),
    ("una esmeralda. El aldeano estará contento", 10),
    ("una manzana dorada", 6),
    ("¡un libro encantado con Reparación!", 3),
    ("un pescado crudo. Bigotes lo quiere", 12),
    ("un trozo de pastel", 10),
    ("una pala de madera rota", 12),
    ("un bloque de tierra. Muy útil, de verdad", 14),
    ("¡un creeper! ...ssssss ¡BUM!", 8),
    ("un huevo. Puede que salga un pollito", 10),
    ("¡un huevo de dragón! Increíble", 1),
    ("una flecha que apuntaba a otro", 8),
]

#!ship: frase según el porcentaje (desde cuánto)
FRASES_SHIP = [
    (90, "¡Pareja legendaria! Ya podéis ir construyendo la casa"),
    (70, "Hay mucha química, como en un soporte para pociones"),
    (50, "Se llevan bien. Con un par de pasteles más, quién sabe"),
    (30, "Algo hay, pero hace falta minar más hondo"),
    (10, "Como un creeper y un gato: mejor de lejos"),
    (0, "Ni con todas las pociones del mundo"),
]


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
