"""Las imágenes del blog de presentación de Bigotes: dos separadores blancos con gatitos y una
maqueta para la vista previa del chat.

Todo se dibuja aquí con el gatito de iconos.py (nada sacado de internet), así no hay licencias de
por medio. Como las tarjetas, solo se dibuja: recibe bytes y devuelve JPEG, sin red ni AltAmino.
"""

from PIL import Image, ImageDraw, ImageOps

from bot.dibujo.iconos import GATO
from bot.dibujo.piezas import a_jpeg, abrir, dibujar_icono, fuente_redonda

ANCHO = 800
ALTO = 120
FONDO = (255, 255, 255)
LINEA = (226, 218, 208)
HUELLA = (227, 154, 59)
TEXTO = (150, 140, 130)


def _huella(dibujo: ImageDraw.ImageDraw, x: int, y: int, tamano: int, color=HUELLA) -> None:
    """Una huella de gato: la almohadilla y cuatro deditos encima."""
    r = tamano // 2
    dibujo.ellipse([x - r, y - r // 2, x + r, y + r], fill=color)
    dedo = max(tamano // 4, 2)
    for dx, dy in ((-r, -r), (-r // 3, -r - dedo), (r // 3, -r - dedo), (r, -r)):
        dibujo.ellipse([x + dx - dedo, y + dy - dedo, x + dx + dedo, y + dy + dedo], fill=color)


def _lienzo() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    lienzo = Image.new("RGB", (ANCHO, ALTO), FONDO)
    return lienzo, ImageDraw.Draw(lienzo)


def separador_gato() -> Image.Image:
    """Una línea fina con el gatito en el centro y una huella a cada lado."""
    lienzo, dibujo = _lienzo()
    medio = ALTO // 2
    pixel = 5
    gato_ancho, gato_alto = 16 * pixel, 13 * pixel
    hueco = gato_ancho // 2 + 50
    dibujo.line([60, medio, ANCHO // 2 - hueco, medio], fill=LINEA, width=3)
    dibujo.line([ANCHO // 2 + hueco, medio, ANCHO - 60, medio], fill=LINEA, width=3)
    _huella(dibujo, ANCHO // 2 - hueco + 18, medio, 16)
    _huella(dibujo, ANCHO // 2 + hueco - 18, medio, 16)
    dibujar_icono(lienzo, GATO, ANCHO // 2 - gato_ancho // 2, medio - gato_alto // 2, pixel)
    return lienzo


def separador_huellas() -> Image.Image:
    """Un caminito de huellas que cruza la imagen, alternando arriba y abajo."""
    lienzo, dibujo = _lienzo()
    medio = ALTO // 2
    pasos = 9
    for i in range(pasos):
        x = 70 + i * (ANCHO - 140) // (pasos - 1)
        y = medio + (-12 if i % 2 else 12)
        _huella(dibujo, x, y, 18)
    return lienzo


def foto_portada(foto: bytes | None, tamano: int = 360) -> Image.Image:
    """La foto de perfil de Bigotes en un cuadro blanco; sin foto, el gatito grande."""
    lienzo = Image.new("RGB", (ANCHO, tamano + 40), FONDO)
    imagen = abrir(foto)
    x = (ANCHO - tamano) // 2
    if imagen is not None:
        lienzo.paste(ImageOps.fit(imagen, (tamano, tamano), Image.Resampling.LANCZOS), (x, 20))
    else:
        pixel = tamano // 16
        dibujar_icono(lienzo, GATO, (ANCHO - 16 * pixel) // 2, 20 + (tamano - 13 * pixel) // 2, pixel)
    return lienzo


def jpeg_gato() -> bytes:
    return a_jpeg(separador_gato())


def jpeg_huellas() -> bytes:
    return a_jpeg(separador_huellas())


def maqueta(foto: bytes | None) -> bytes:
    """Cómo quedarán las imágenes del blog, de arriba abajo: la foto, el separador del gatito,
    el texto (aquí solo un rótulo) y el de huellas. Es lo que se ve en la vista previa del chat."""
    partes = [foto_portada(foto), separador_gato()]
    rotulo, dibujo = _lienzo()
    dibujo.text((ANCHO // 2, ALTO // 2), "(aquí va el texto del blog)", font=fuente_redonda(600, 30),
                fill=TEXTO, anchor="mm")
    partes += [rotulo, separador_huellas()]
    lienzo = Image.new("RGB", (ANCHO, sum(p.height for p in partes)), FONDO)
    y = 0
    for parte in partes:
        lienzo.paste(parte, (0, y))
        y += parte.height
    return a_jpeg(lienzo)
