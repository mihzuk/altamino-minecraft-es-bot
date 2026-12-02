"""Tarjetas de la colección de mobs: la de un mob (al encontrarlo o con !mob) y el álbum.

Como las demás tarjetas, aquí solo se dibuja: reciben los datos preparados y devuelven JPEG.
Los mobs se dibujan con su cara de 8 x 8 (bot/datos/temas/minecraft/mobs.json), en grande y sin suavizar.
"""

from dataclasses import dataclass, field

from PIL import Image, ImageDraw

from bot.dibujo import visuales
from bot.dibujo.iconos import ESTRELLA
from bot.dibujo.piezas import (
    AZUL_NOCHE,
    BLANCO,
    CASILLA,
    PANEL,
    TEXTO_GRIS,
    TEXTO_OSCURO,
    a_jpeg,
    dibujar_icono,
    firma,
    fuente_pixel,
    fuente_redonda,
    nombre_dibujable,
    recortar,
    texto_con_sombra,
)

#el color de cada rareza (las claves de bot/funciones/coleccion/coleccion.py)
COLOR_RAREZA = {
    "comun": (168, 168, 168),
    "poco_comun": (86, 196, 86),
    "raro": (78, 148, 250),
    "epico": (178, 98, 240),
    "legendario": (250, 188, 36),
}
#los mobs que aún no tiene se ven como una sombra con una interrogación
SILUETA = (70, 70, 82)
FONDO_CASILLA = (30, 30, 36)
TEXTO_CLARO = (232, 232, 242)


def _silueta(icono):
    rejilla, colores = icono
    return rejilla, {letra: SILUETA for letra in colores}


def _destellos(dibujo: ImageDraw.ImageDraw, caja, color=(255, 236, 120)) -> None:
    """Cruces de luz alrededor de algo brillante."""
    x0, y0, x1, y1 = caja
    for x, y, lado in ((x0 - 18, y0 + 20, 6), (x1 + 10, y0 - 6, 8), (x1 + 16, y1 - 40, 5),
                       (x0 - 8, y1 - 10, 7), ((x0 + x1) // 2, y0 - 26, 6)):
        dibujo.rectangle((x - lado, y - 1, x + lado, y + 1), fill=color)
        dibujo.rectangle((x - 1, y - lado, x + 1, y + lado), fill=color)


def _partir(dibujo: ImageDraw.ImageDraw, texto: str, fuente, ancho: float, maximo: int) -> list[str]:
    """Parte el texto en líneas que quepan en el ancho (como mucho, maximo líneas)."""
    lineas: list[str] = []
    actual = ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if dibujo.textlength(prueba, font=fuente) <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    if len(lineas) > maximo:
        lineas = lineas[:maximo]
        lineas[-1] = recortar(dibujo, lineas[-1] + " …", fuente, ancho)
    return lineas


# ---------- la tarjeta de un mob ----------

@dataclass
class DatosMob:
    nombre: str
    #el dibujo de su cara (formato de iconos.py)
    icono: tuple
    rareza: str
    nombre_rareza: str
    #el paisaje donde vive (clave de escenas.py, o "llanura")
    lugar: str
    dato: str
    #la línea de debajo del nombre: "¡Nuevo en tu colección!", "Ya tienes 3"...
    estado: str
    #abajo a la derecha: "Colección 12/40"
    pie: str = ""
    brillante: bool = False
    #si aún no lo tiene, se ve su sombra
    silueta: bool = False
    tema: str = "minecraft"


def tarjeta_mob(datos: DatosMob, logo: bytes | None = None) -> bytes:
    ancho, alto, margen = 1000, 600, 48
    altura_suelo = 330
    lienzo = Image.new("RGB", (ancho, alto))
    oscuro = visuales.dibujar_fondo(lienzo, datos.tema, altura_suelo, datos.lugar)
    dibujo = ImageDraw.Draw(lienzo)
    color = COLOR_RAREZA.get(datos.rareza, BLANCO)

    #el mob en grande, en una casilla con el color de su rareza, de pie sobre el suelo
    pixel = 24
    lado = 8 * pixel
    x, y = margen + 32, altura_suelo - lado - 30
    visuales.panel(dibujo, (x - 14, y - 14, x + lado + 14, y + lado + 14), datos.tema,
                   (color, BLANCO, color), 6)
    dibujo.rectangle((x - 4, y - 4, x + lado + 4, y + lado + 4), fill=FONDO_CASILLA)
    dibujar_icono(lienzo, _silueta(datos.icono) if datos.silueta else datos.icono, x, y, pixel)
    if datos.silueta:
        texto_con_sombra(dibujo, (x + lado // 2, y + lado // 2), "?", fuente_pixel(700, 120), anchor="mm")
    if datos.brillante:
        _destellos(dibujo, (x - 14, y - 14, x + lado + 14, y + lado + 14))

    #a la derecha: la rareza, el nombre y el estado
    x_texto = x + lado + 60
    ancho_texto = ancho - x_texto - margen
    etiqueta = datos.nombre_rareza.upper() + (" · BRILLANTE" if datos.brillante else "")
    fuente_etiqueta = visuales.fuente_titulo(datos.tema, 700, 28)
    largo = dibujo.textlength(etiqueta, font=fuente_etiqueta)
    visuales.panel(dibujo, (x_texto, y + 4, x_texto + largo + 36, y + 50), datos.tema,
                   (color, BLANCO, (40, 40, 40)), 3)
    dibujo.text((x_texto + 18, y + 28), etiqueta, font=fuente_etiqueta, fill=(20, 20, 20), anchor="lm")
    fuente_nombre = visuales.fuente_titulo(datos.tema, 700, 66)
    texto_con_sombra(dibujo, (x_texto, y + 138), recortar(dibujo, nombre_dibujable(datos.nombre), fuente_nombre,
                                                           ancho_texto), fuente_nombre)
    fuente_estado = fuente_redonda(900, 30)
    dibujo.text((x_texto, y + 186), recortar(dibujo, datos.estado, fuente_estado, ancho_texto), font=fuente_estado,
                fill=TEXTO_CLARO if oscuro else AZUL_NOCHE, anchor="ls")

    #abajo, en la tierra: el dato curioso y la colección
    caja = (margen, altura_suelo + 50, ancho - margen, altura_suelo + 196)
    visuales.panel(dibujo, caja, datos.tema)
    fuente_dato = fuente_redonda(800, 27)
    lineas = _partir(dibujo, datos.dato, fuente_dato, caja[2] - caja[0] - 56, 2)
    for i, linea in enumerate(lineas):
        dibujo.text((caja[0] + 28, caja[1] + 48 + i * 38), linea, font=fuente_dato, fill=TEXTO_OSCURO, anchor="ls")
    if datos.pie:
        dibujo.text((caja[2] - 28, caja[3] - 24), datos.pie, font=fuente_pixel(500, 24), fill=TEXTO_GRIS, anchor="rs")

    firma(lienzo, logo, 30, datos.tema, visuales.panel)
    return a_jpeg(lienzo)


# ---------- el álbum ----------

@dataclass
class CasillaAlbum:
    icono: tuple
    rareza: str
    #cuántos tiene (0: no lo tiene, se ve su sombra) y si alguno es brillante
    copias: int = 0
    brillante: bool = False


@dataclass
class DatosAlbum:
    nombre: str
    casillas: list[CasillaAlbum]
    #por rareza: (clave, cuántos distintos tiene, cuántos hay)
    rarezas: list[tuple[str, int, int]] = field(default_factory=list)
    tema: str = "minecraft"


def tarjeta_album(datos: DatosAlbum, logo: bytes | None = None) -> bytes:
    ancho, margen = 1000, 48
    columnas, lado, hueco = 8, 96, 12
    filas = -(-len(datos.casillas) // columnas)
    altura_suelo = 190
    y_rejilla = altura_suelo + 70
    alto = y_rejilla + filas * (lado + hueco) - hueco + 110
    lienzo = Image.new("RGB", (ancho, alto))
    visuales.dibujar_fondo(lienzo, datos.tema, altura_suelo)
    dibujo = ImageDraw.Draw(lienzo)

    #cabecera: de quién es, cuántos tiene y cuántos por rareza
    tiene = sum(1 for c in datos.casillas if c.copias)
    fuente_titulo = visuales.fuente_titulo(datos.tema, 700, 54)
    titulo = recortar(dibujo, f"Colección de {nombre_dibujable(datos.nombre)}", fuente_titulo, ancho - 2 * margen - 200)
    texto_con_sombra(dibujo, (margen, 82), titulo, fuente_titulo)
    texto_con_sombra(dibujo, (ancho - margen, 82), f"{tiene}/{len(datos.casillas)}", fuente_redonda(900, 56),
                     anchor="rs")
    fuente_rareza = fuente_redonda(900, 24)
    x = margen
    for clave, suyos, todos in datos.rarezas:
        dibujo.rectangle((x, 122, x + 20, 142), fill=COLOR_RAREZA.get(clave, BLANCO), outline=(0, 0, 0), width=2)
        texto = f"{suyos}/{todos}"
        dibujo.text((x + 30, 132), texto, font=fuente_rareza, fill=AZUL_NOCHE, anchor="lm")
        x += 30 + int(dibujo.textlength(texto, font=fuente_rareza)) + 34

    #la rejilla, sobre un panel del inventario
    ancho_rejilla = columnas * lado + (columnas - 1) * hueco
    x0 = (ancho - ancho_rejilla) // 2
    visuales.panel(dibujo, (x0 - 24, y_rejilla - 24, x0 + ancho_rejilla + 24,
                            y_rejilla + filas * (lado + hueco) - hueco + 24), datos.tema, PANEL, 4)
    fuente_copias = fuente_redonda(900, 22)
    for i, casilla in enumerate(datos.casillas):
        fila, columna = divmod(i, columnas)
        cx, cy = x0 + columna * (lado + hueco), y_rejilla + fila * (lado + hueco)
        visuales.panel(dibujo, (cx, cy, cx + lado, cy + lado), datos.tema, CASILLA, 4)
        pixel = 9
        margen_icono = (lado - 8 * pixel) // 2
        if casilla.copias:
            dibujo.rectangle((cx + 4, cy + lado - 9, cx + lado - 4, cy + lado - 4), fill=COLOR_RAREZA[casilla.rareza])
            dibujar_icono(lienzo, casilla.icono, cx + margen_icono, cy + margen_icono - 2, pixel)
        else:
            dibujo.text((cx + lado // 2, cy + lado // 2), "?", font=fuente_pixel(700, 48), fill=(90, 90, 90),
                        anchor="mm")
        if casilla.brillante:
            dibujar_icono(lienzo, ESTRELLA, cx + lado - 30, cy + 6, 2)
        if casilla.copias > 1:
            texto_con_sombra(dibujo, (cx + lado - 8, cy + lado - 10), f"x{casilla.copias}", fuente_copias,
                             desplazamiento=2, anchor="rs")

    firma(lienzo, logo, 34, datos.tema, visuales.panel)
    return a_jpeg(lienzo)
