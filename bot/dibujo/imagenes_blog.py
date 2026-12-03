"""Las imágenes del blog de presentación de Bigotes.

En Amino, las primeras imágenes de un blog son las que se ven en el feed. El orden clásico: la
portada (aquí, la foto de Bigotes) y dos imágenes blancas, para que en el feed solo se vea la
portada. Si Bigotes no tiene foto, la portada es el gatito dibujado.

Como las tarjetas, aquí solo se dibuja: recibe bytes y devuelve JPEG, sin red ni AltAmino.
"""

from PIL import Image, ImageDraw, ImageOps

from bot.dibujo.iconos import GATO
from bot.dibujo.piezas import a_jpeg, abrir, dibujar_icono, fuente_redonda

#las imágenes del blog son cuadradas, como las del feed de Amino
LADO = 800
BLANCO = (255, 255, 255)
BORDE = (210, 204, 196)
TEXTO = (120, 112, 104)


def portada(foto: bytes | None) -> Image.Image:
    """La foto de perfil de Bigotes, cuadrada; sin foto, el gatito grande sobre blanco."""
    imagen = abrir(foto)
    if imagen is not None:
        return ImageOps.fit(imagen, (LADO, LADO), Image.Resampling.LANCZOS)
    lienzo = Image.new("RGB", (LADO, LADO), BLANCO)
    pixel = LADO // 20
    dibujar_icono(lienzo, GATO, (LADO - 16 * pixel) // 2, (LADO - 13 * pixel) // 2, pixel)
    return lienzo


def jpeg_portada(foto: bytes | None) -> bytes:
    return a_jpeg(portada(foto))


def jpeg_blanca() -> bytes:
    return a_jpeg(Image.new("RGB", (LADO, LADO), BLANCO))


def maqueta(foto: bytes | None) -> bytes:
    """Cómo se verán las imágenes del blog, en su orden: 1 la portada, 2 y 3 blancas."""
    lado, margen, alto_texto = 300, 30, 60
    ancho = 3 * lado + 4 * margen
    lienzo = Image.new("RGB", (ancho, lado + 2 * margen + alto_texto), BLANCO)
    dibujo = ImageDraw.Draw(lienzo)
    fuente = fuente_redonda(800, 30)
    piezas = [portada(foto).resize((lado, lado), Image.Resampling.LANCZOS),
              Image.new("RGB", (lado, lado), BLANCO), Image.new("RGB", (lado, lado), BLANCO)]
    for numero, pieza in enumerate(piezas, start=1):
        x = margen + (numero - 1) * (lado + margen)
        lienzo.paste(pieza, (x, margen))
        dibujo.rectangle([x - 1, margen - 1, x + lado, margen + lado], outline=BORDE, width=2)
        dibujo.text((x + lado // 2, margen + lado + alto_texto // 2 + 10), str(numero), font=fuente,
                    fill=TEXTO, anchor="mm")
    return a_jpeg(lienzo)
