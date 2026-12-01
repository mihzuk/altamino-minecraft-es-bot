"""Los marcos que se compran para la foto de la tarjeta de perfil.

Un marco es un borde grueso hecho de cuadritos de colores (como un bloque de Minecraft) con
relieve: claro arriba a la izquierda y oscuro abajo a la derecha. Algunos llevan gemas en las
esquinas. Sin marco, la foto va en una casilla del inventario, como siempre.
"""

import random
from dataclasses import dataclass

from PIL import Image, ImageDraw

Color = tuple[int, int, int]


@dataclass(frozen=True)
class Marco:
    #los colores de los cuadritos del borde
    colores: tuple[Color, ...]
    luz: Color
    sombra: Color
    #si tiene, una gema en cada esquina
    gema: Color | None = None


MARCOS: dict[str, Marco] = {
    "piedra": Marco(((125, 125, 125), (112, 112, 112), (138, 138, 138), (101, 101, 101)),
                    (170, 170, 170), (70, 70, 70)),
    "hierro": Marco(((216, 216, 216), (200, 200, 200), (232, 232, 232)), (255, 255, 255), (130, 130, 130)),
    "oro": Marco(((245, 213, 59), (228, 190, 40), (252, 232, 110)), (255, 250, 190), (170, 120, 20)),
    "diamante": Marco(((77, 232, 224), (54, 200, 196), (140, 244, 236)), (210, 255, 250), (20, 140, 136),
                      gema=(255, 255, 255)),
    "obsidiana": Marco(((30, 18, 48), (44, 26, 70), (22, 12, 34), (60, 36, 92)), (110, 70, 160), (10, 6, 16),
                       gema=(190, 110, 255)),
    #exclusivos: vencer al Dragón del End y completar la colección de mobs
    "dragon": Marco(((26, 22, 30), (40, 34, 48), (60, 56, 66), (18, 14, 22)), (210, 90, 250), (8, 6, 10),
                    gema=(210, 90, 250)),
    "coleccionista": Marco(((245, 213, 59), (65, 205, 112), (228, 190, 40), (23, 153, 74)), (255, 250, 190),
                           (120, 90, 10), gema=(65, 205, 112)),
}

#lo que mide de grueso cada marco (los cuadritos son la mitad)
GROSOR = 14


def foto_con_marco(lienzo: Image.Image, foto: Image.Image, x: int, y: int, clave: str) -> None:
    """Pega la foto en (x, y) con el marco alrededor, por fuera de la foto."""
    marco = MARCOS[clave]
    dibujo = ImageDraw.Draw(lienzo)
    g, ancho, alto = GROSOR, foto.width, foto.height
    x0, y0, x1, y1 = x - g, y - g, x + ancho + g - 1, y + alto + g - 1
    #los cuadritos del borde (siempre iguales para el mismo marco)
    azar = random.Random(clave)
    lado = g // 2
    for cy in range(y0, y1 + 1, lado):
        for cx in range(x0, x1 + 1, lado):
            dentro = x <= cx < x + ancho and y <= cy < y + alto
            if not dentro:
                dibujo.rectangle((cx, cy, min(cx + lado - 1, x1), min(cy + lado - 1, y1)),
                                 fill=azar.choice(marco.colores))
    #el relieve: luz arriba y a la izquierda, sombra abajo y a la derecha, por fuera y por dentro
    r = 3
    dibujo.rectangle((x0, y0, x1, y0 + r - 1), fill=marco.luz)
    dibujo.rectangle((x0, y0, x0 + r - 1, y1), fill=marco.luz)
    dibujo.rectangle((x0, y1 - r + 1, x1, y1), fill=marco.sombra)
    dibujo.rectangle((x1 - r + 1, y0, x1, y1), fill=marco.sombra)
    dibujo.rectangle((x - r, y - r, x + ancho + r - 1, y - 1), fill=marco.sombra)
    dibujo.rectangle((x - r, y - r, x - 1, y + alto + r - 1), fill=marco.sombra)
    #un contorno negro fino, para que se separe del fondo
    dibujo.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), outline=(0, 0, 0), width=2)
    if marco.gema:
        for gx, gy in ((x0, y0), (x1 - g + 1, y0), (x0, y1 - g + 1), (x1 - g + 1, y1 - g + 1)):
            dibujo.rectangle((gx + 2, gy + 2, gx + g - 3, gy + g - 3), fill=marco.gema)
            dibujo.rectangle((gx + 4, gy + 4, gx + 7, gy + 7), fill=(255, 255, 255))
    lienzo.paste(foto, (x, y))
