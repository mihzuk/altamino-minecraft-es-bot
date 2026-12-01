"""Tableros de juegos como imagen (ajedrez, damas): casillas de madera y fichas con la inicial
de cada pieza en español."""

from PIL import Image, ImageDraw

from bot.dibujo import piezas

CASILLA = 72
MARGEN = 36
CLARA = (238, 214, 176)
OSCURA = (176, 128, 88)
#la última jugada se resalta
RESALTE_CLARA = (246, 236, 140)
RESALTE_OSCURA = (214, 190, 92)
FONDO = (40, 30, 24)
BLANCA = ((250, 250, 246), (70, 60, 52))
NEGRA = ((44, 40, 40), (226, 214, 196))
#letra de cada pieza (inglés por dentro, español en el tablero)
LETRAS = {"K": "R", "Q": "D", "R": "T", "B": "A", "N": "C", "P": "P"}


def _a_jpeg(lienzo: Image.Image) -> bytes:
    import io
    salida = io.BytesIO()
    lienzo.convert("RGB").save(salida, format="JPEG", quality=88, subsampling=0)
    return salida.getvalue()


def tablero(casillas: list[str], resaltadas: set[int] | frozenset[int] = frozenset(), letras: dict[str, str] | None = None) -> bytes:
    """Un tablero de 8x8. casillas: 64 letras (índice fila * 8 + columna, fila 0 abajo); "."
    vacía, mayúscula pieza clara, minúscula pieza oscura."""
    letras = letras or LETRAS
    lado = CASILLA * 8 + MARGEN * 2
    lienzo = Image.new("RGB", (lado, lado), FONDO)
    dibujo = ImageDraw.Draw(lienzo)
    fuente_pieza = piezas.fuente_redonda(900, 34)
    fuente_coord = piezas.fuente_redonda(800, 20)
    for fila in range(8):
        for col in range(8):
            indice = fila * 8 + col
            x = MARGEN + col * CASILLA
            y = MARGEN + (7 - fila) * CASILLA
            clara = (fila + col) % 2 == 1
            if indice in resaltadas:
                color = RESALTE_CLARA if clara else RESALTE_OSCURA
            else:
                color = CLARA if clara else OSCURA
            dibujo.rectangle((x, y, x + CASILLA - 1, y + CASILLA - 1), fill=color)
            pieza = casillas[indice]
            if pieza == ".":
                continue
            relleno, borde = BLANCA if pieza.isupper() else NEGRA
            r = CASILLA // 2 - 8
            cx, cy = x + CASILLA // 2, y + CASILLA // 2
            dibujo.ellipse((cx - r, cy - r, cx + r, cy + r), fill=relleno, outline=borde, width=4)
            dibujo.text((cx, cy + 2), letras.get(pieza.upper(), pieza.upper()), font=fuente_pieza,
                        fill=borde, anchor="mm")
    #coordenadas: letras abajo y arriba, números a los lados
    for i in range(8):
        letra = "abcdefgh"[i]
        x = MARGEN + i * CASILLA + CASILLA // 2
        for y in (MARGEN // 2, lado - MARGEN // 2):
            dibujo.text((x, y), letra, font=fuente_coord, fill=CLARA, anchor="mm")
        y = MARGEN + (7 - i) * CASILLA + CASILLA // 2
        for x in (MARGEN // 2, lado - MARGEN // 2):
            dibujo.text((x, y), str(i + 1), font=fuente_coord, fill=CLARA, anchor="mm")
    return _a_jpeg(lienzo)
