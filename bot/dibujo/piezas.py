"""Las piezas comunes de todas las tarjetas: colores, paneles del inventario, cielo y suelo,
texto con sombra, fuentes, fotos y la firma de Bigotes.

Las texturas de los bloques son del juego libre Minetest Game (CC BY-SA 3.0, autores en
recursos/texturas/CREDITOS.md). No se usan texturas ni logos de Mojang.
"""

import hashlib
import io
import os
import random
import unicodedata
from collections.abc import Callable
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont, ImageOps

from bot.dibujo.iconos import GATO

RECURSOS = os.path.join(os.path.dirname(__file__), "recursos")

#colores
BLANCO = (255, 255, 255)
SOMBRA_BLANCO = (63, 63, 63)
TEXTO_OSCURO = (52, 52, 52)
TEXTO_GRIS = (88, 88, 88)
AZUL_NOCHE = (32, 52, 96)
VERDE_XP = (128, 255, 32)
CONTORNO_XP = (24, 52, 0)

#paneles al estilo del inventario: relleno, luz arriba a la izquierda y sombra abajo a la derecha
PANEL = ((198, 198, 198), (255, 255, 255), (85, 85, 85))
CASILLA = ((139, 139, 139), (55, 55, 55), (255, 255, 255))


def dibujar_icono(lienzo: Image.Image, icono, x: int, y: int, pixel: int) -> None:
    """Dibuja un icono en un hueco de 12 x pixel de lado."""
    #textura de Minetest: se amplía a un múltiplo de sus 16 píxeles y se centra en el hueco
    if isinstance(icono[0], str):
        de_minetest = textura(icono[0])
        if de_minetest is not None:
            hueco = 12 * pixel
            veces = max(1, round(hueco / 16))
            imagen = ampliar(de_minetest, 16 * veces)
            margen = (hueco - imagen.width) // 2
            lienzo.paste(imagen, (x + margen, y + margen), imagen)
            return
        icono = icono[1]
    rejilla, colores = icono
    dibujo = ImageDraw.Draw(lienzo)
    for fila, linea in enumerate(rejilla):
        for columna, letra in enumerate(linea):
            if letra in colores:
                x0, y0 = x + columna * pixel, y + fila * pixel
                dibujo.rectangle([x0, y0, x0 + pixel - 1, y0 + pixel - 1], fill=colores[letra])


def _bloque(tipo: str, tamano: int, semilla: int) -> Image.Image:
    """Un bloque de 8 x 8 cuadritos: hierba, tierra o piedra. Siempre igual para la misma semilla."""
    azar = random.Random(semilla)
    tierra = [(134, 96, 67), (121, 85, 58), (150, 108, 74), (108, 76, 52)]
    hierba = [(106, 170, 64), (93, 155, 55), (122, 186, 74)]
    piedra = [(125, 125, 125), (112, 112, 112), (138, 138, 138), (101, 101, 101)]
    bloque = Image.new("RGB", (8, 8))
    for y in range(8):
        for x in range(8):
            if tipo == "hierba" and (y < 2 or (y == 2 and azar.random() < 0.5)):
                color = azar.choice(hierba)
            elif tipo == "piedra":
                color = azar.choice(piedra)
            else:
                color = azar.choice(tierra)
            bloque.putpixel((x, y), color)
    return bloque.resize((tamano, tamano), Image.Resampling.NEAREST)


TEXTURAS = os.path.join(RECURSOS, "texturas")


@lru_cache(maxsize=32)
def textura(nombre: str) -> Image.Image | None:
    """Una textura de Minetest (ver recursos/texturas/CREDITOS.md), o None si no está."""
    try:
        with Image.open(os.path.join(TEXTURAS, f"{nombre}.png")) as archivo:
            return archivo.convert("RGBA")
    except OSError:
        return None


def ampliar(textura: Image.Image, tamano: int) -> Image.Image:
    #sin suavizar, para que los píxeles se vean como en el juego
    return textura.resize((tamano, tamano), Image.Resampling.NEAREST)


#minerales que a veces aparecen dentro de la piedra, con su probabilidad
_MINERALES = (("default_mineral_iron", 0.09), ("default_mineral_gold", 0.05),
              ("default_mineral_diamond", 0.03))


def _bloque_textura(tipo: str, tamano: int, semilla: int) -> Image.Image | None:
    """El bloque hecho con las texturas de Minetest. None si falta alguna."""
    tierra = textura("default_dirt")
    if tipo == "hierba":
        #en Minetest el lateral de la hierba es una capa que va encima de la tierra
        capa = textura("default_grass_side")
        if tierra is None or capa is None:
            return None
        return ampliar(Image.alpha_composite(tierra, capa), tamano)
    if tipo == "tierra":
        return ampliar(tierra, tamano) if tierra is not None else None
    piedra = textura("default_stone")
    if piedra is None:
        return None
    azar = random.Random(semilla).random()
    acumulado = 0.0
    for mineral, probabilidad in _MINERALES:
        acumulado += probabilidad
        capa = textura(mineral)
        if azar < acumulado and capa is not None:
            piedra = Image.alpha_composite(piedra, capa)
            break
    return ampliar(piedra, tamano)


_TIPOS_LLANURA = ("hierba", "tierra", "piedra")


def _bloque_llanura(capa: int, tamano: int, semilla: int) -> Image.Image:
    """Hierba, tierra o piedra con las texturas de Minetest (o dibujadas, si faltan)."""
    tipo = _TIPOS_LLANURA[capa]
    return _bloque_textura(tipo, tamano, semilla) or _bloque(tipo, tamano, semilla)


def suelo(lienzo: Image.Image, y: int, tamano: int = 40, oscurecer: float = 0.45,
          bloques=_bloque_llanura) -> None:
    """Una fila de bloques de superficie en y, debajo dos filas de la capa media y luego la del
    fondo hasta el final, oscurecidas para que lo que se ponga encima se lea bien.

    bloques(capa, tamano, semilla) dibuja un bloque: capa 0 superficie, 1 media, 2 fondo. Por
    defecto, la hierba, la tierra y la piedra de la llanura."""
    capas = Image.new("RGB", (lienzo.width, lienzo.height - y))
    for fila in range(0, capas.height, tamano):
        capa = 0 if fila == 0 else (1 if fila < tamano * 3 else 2)
        for x in range(0, capas.width, tamano):
            #semilla fija para cada posición: el suelo sale siempre igual
            semilla = x * 7919 + fila * 104729 + capa
            capas.paste(bloques(capa, tamano, semilla).convert("RGB"), (x, fila))
    if oscurecer:
        sombra = Image.new("RGB", capas.size, (12, 8, 6))
        debajo = capas.crop((0, tamano, capas.width, capas.height))
        debajo = Image.blend(debajo, sombra.crop((0, 0, debajo.width, debajo.height)), oscurecer)
        capas.paste(debajo, (0, tamano))
    lienzo.paste(capas, (0, y))


CIELO_AZUL = ((104, 160, 255), (172, 207, 255))


def mezclar(a: tuple, b: tuple, t: float) -> tuple:
    """El color que hay a una fracción t del camino entre a y b."""
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b, strict=True))


def cielo(lienzo: Image.Image, alto: int, nubes=((70, 34, 150), (560, 56, 200), (860, 22, 120)),
          colores=CIELO_AZUL, color_nubes=(242, 247, 255)) -> None:
    """Cielo en franjas, con nubes cuadradas como las de Minecraft (x, y, ancho de cada una)."""
    dibujo = ImageDraw.Draw(lienzo)
    arriba, abajo = colores
    franjas = 8
    for i in range(franjas):
        t = i / (franjas - 1)
        dibujo.rectangle([0, i * alto // franjas, lienzo.width, (i + 1) * alto // franjas],
                         fill=mezclar(arriba, abajo, t))
    for x, y, ancho in nubes:
        dibujo.rectangle([x, y, x + ancho, y + 24], fill=color_nubes)
        dibujo.rectangle([x + 24, y - 16, x + ancho - 40, y], fill=color_nubes)


def panel(dibujo: ImageDraw.ImageDraw, caja, estilo=PANEL, borde: int = 4) -> None:
    """Un recuadro con relieve, como el inventario (o hundido, como una casilla)."""
    x0, y0, x1, y1 = caja
    relleno, luz, sombra = estilo
    dibujo.rectangle([x0 - borde, y0 - borde, x1 + borde, y1 + borde], fill=(0, 0, 0))
    dibujo.rectangle([x0, y0, x1, y1], fill=sombra)
    dibujo.rectangle([x0, y0, x1 - borde, y1 - borde], fill=luz)
    dibujo.rectangle([x0 + borde, y0 + borde, x1 - borde, y1 - borde], fill=relleno)


def texto_con_sombra(dibujo, xy, texto, fuente, color=BLANCO, sombra=SOMBRA_BLANCO, desplazamiento=4,
                      anchor="ls") -> None:
    """Texto con la sombra dura de los letreros de Minecraft."""
    x, y = xy
    dibujo.text((x + desplazamiento, y + desplazamiento), texto, font=fuente, fill=sombra, anchor=anchor)
    dibujo.text((x, y), texto, font=fuente, fill=color, anchor=anchor)


def texto_con_contorno(dibujo, xy, texto, fuente, color, contorno, grosor=3, anchor="ls") -> None:
    """Texto con contorno, como el número de nivel de la barra de experiencia."""
    x, y = xy
    for dx in (-grosor, 0, grosor):
        for dy in (-grosor, 0, grosor):
            if dx or dy:
                dibujo.text((x + dx, y + dy), texto, font=fuente, fill=contorno, anchor=anchor)
    dibujo.text((x, y), texto, font=fuente, fill=color, anchor=anchor)


# ---------- fotos y nombres ----------

@lru_cache(maxsize=32)
def _fuente(familia: str, peso: int, tamano: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(os.path.join(RECURSOS, f"{familia}-{peso}.ttf"), tamano)
    except OSError:
        #si falta la fuente, la de Pillow (fea, pero no rompe nada)
        return ImageFont.load_default(tamano)


def fuente_pixel(peso: int, tamano: int):
    return _fuente("pixelify", peso, tamano)


def fuente_redonda(peso: int, tamano: int):
    return _fuente("nunito", peso, tamano)


def nombre_dibujable(nombre: str | None, por_defecto: str = "aventurero") -> str:
    """Deja solo letras que la fuente sabe dibujar.

    Las letras de fantasía (𝑀𝒶𝓇𝒾) se convierten en normales; los emojis y los símbolos raros
    se quitan, porque saldrían como cuadrados.
    """
    if not nombre:
        return por_defecto
    normal = unicodedata.normalize("NFKC", nombre)
    limpio = "".join(
        c for c in normal
        if (ord(c) < 0x250 and unicodedata.category(c)[0] in "LNPSZ") or c in "¡¿·–—…"
    )
    limpio = " ".join(limpio.split())
    return limpio or por_defecto


def recortar(dibujo: ImageDraw.ImageDraw, texto: str, fuente, ancho: float) -> str:
    """Corta el texto con "…" para que quepa en el ancho dado."""
    if dibujo.textlength(texto, font=fuente) <= ancho:
        return texto
    while texto and dibujo.textlength(texto + "…", font=fuente) > ancho:
        texto = texto[:-1]
    return texto.rstrip() + "…"


#colores para las fotos que faltan (se elige uno según el nombre, siempre el mismo)
_COLORES_INICIAL = [(93, 155, 55), (227, 154, 59), (77, 170, 200), (150, 108, 74), (160, 90, 200)]


def abrir(foto: bytes | None) -> Image.Image | None:
    if not foto:
        return None
    try:
        with Image.open(io.BytesIO(foto)) as original:
            #los GIF animados: solo el primer fotograma
            original.seek(0)
            return original.convert("RGB")
    except Exception:
        return None


def foto_cuadrada(foto: bytes | None, nombre: str, tamano: int) -> Image.Image:
    """La foto de perfil, cuadrada como todo en Minecraft. Si no hay, su inicial sobre un color."""
    imagen = abrir(foto)
    if imagen is not None:
        return ImageOps.fit(imagen, (tamano, tamano), Image.Resampling.LANCZOS)
    indice = int(hashlib.md5(nombre.encode()).hexdigest(), 16) % len(_COLORES_INICIAL)
    lienzo = Image.new("RGB", (tamano, tamano), _COLORES_INICIAL[indice])
    dibujo = ImageDraw.Draw(lienzo)
    texto_con_sombra(dibujo, (tamano / 2, tamano / 2), (nombre[:1] or "?").upper(),
                      fuente_pixel(700, int(tamano * 0.55)), desplazamiento=max(tamano // 24, 2), anchor="mm")
    return lienzo


def foto_en_casilla(lienzo: Image.Image, foto: Image.Image, x: int, y: int, borde: int = 4,
                    tema: str = "minecraft", panel_tematico: Callable[..., None] | None = None) -> None:
    """La foto con el marco visual de la comunidad."""
    caja = (x - borde, y - borde, x + foto.width + borde - 1, y + foto.height + borde - 1)
    if tema == "minecraft":
        panel(ImageDraw.Draw(lienzo), caja, CASILLA, borde)
    else:
        if panel_tematico is None:
            raise ValueError("panel_tematico es obligatorio para marcos fuera de Minecraft")
        panel_tematico(ImageDraw.Draw(lienzo), caja, tema, borde=borde)
    lienzo.paste(foto, (x, y))


def logo_bigotes(lienzo: Image.Image, logo: bytes | None, x: int, y: int, tamano: int,
                 tema: str = "minecraft", panel_tematico: Callable[..., None] | None = None) -> None:
    """La foto de perfil de Bigotes en AltAmino; si no se pudo descargar, el gatito dibujado."""
    imagen = abrir(logo)
    if imagen is not None:
        foto_en_casilla(lienzo, ImageOps.fit(imagen, (tamano, tamano), Image.Resampling.LANCZOS),
                         x, y, 3, tema, panel_tematico)
        return
    pixel = max(tamano // 16, 1)
    dibujar_icono(lienzo, GATO, x, y + (tamano - 13 * pixel) // 2, pixel)


def firma(lienzo: Image.Image, logo: bytes | None, margen: int, tema: str = "minecraft",
          panel_tematico: Callable[..., None] | None = None) -> None:
    """Bigotes pequeño y su nombre abajo a la derecha (igual en todas las comunidades)."""
    dibujo = ImageDraw.Draw(lienzo)
    fuente = fuente_pixel(500, 24)
    texto = "Bigotes"
    ancho = dibujo.textlength(texto, font=fuente)
    y = lienzo.height - margen
    x_texto = lienzo.width - margen - ancho
    texto_con_sombra(dibujo, (x_texto, y), texto, fuente, desplazamiento=2, anchor="lm")
    logo_bigotes(lienzo, logo, int(x_texto - 50), int(y - 18), 36, tema, panel_tematico)


#se dibuja a 1000 px de ancho y se reduce a 800 al guardar: en el móvil se ve igual y la
#imagen pesa un 40 % menos, así llega antes al chat
ANCHO_FINAL = 800


def a_jpeg(lienzo: Image.Image) -> bytes:
    imagen = lienzo.convert("RGB")
    if imagen.width > ANCHO_FINAL:
        alto = round(imagen.height * ANCHO_FINAL / imagen.width)
        imagen = imagen.resize((ANCHO_FINAL, alto), Image.Resampling.LANCZOS)
    salida = io.BytesIO()
    #subsampling=0 para que el texto y los píxeles salgan nítidos
    imagen.save(salida, format="JPEG", quality=85, subsampling=0)
    return salida.getvalue()

