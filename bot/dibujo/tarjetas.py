"""Tarjetas como imagen para !perfil y !top, con aire de Minecraft.

Aquí solo se dibuja: las funciones reciben los datos ya preparados (y las fotos en bytes) y
devuelven la imagen en JPEG. No hay red ni AltAmino, así se pueden probar solas.

Las texturas de los bloques y de casi todos los objetos son del juego libre Minetest Game
(CC BY-SA 3.0, autores en recursos/texturas/CREDITOS.md). La esmeralda, los paneles del
inventario, el cielo y los dibujos de respaldo (por si falta una textura) están hechos aquí.
No se usan texturas ni logos de Mojang.

Criterios de diseño:
- Lo más importante, la foto y el nombre, se ve primero y en grande.
- Contraste alto y letra grande, porque en el móvil la imagen se ve pequeña.
- En el ranking: puesto, foto, nombre y número a la derecha; los tres primeros con diamante,
  oro y hierro.
"""

import hashlib
import io
import os
import random
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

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


# ---------- pixel art ----------

def _paleta(**colores):
    return {letra: color for letra, color in colores.items()}


#cada icono es una rejilla de letras; cada letra un color (el punto es transparente)
ESMERALDA = ([
    ".....kk.....",
    "....kGGk....",
    "...kGLGGk...",
    "..kGLLGGGk..",
    ".kGLGGGGGDk.",
    "kGGGGGGGGDDk",
    "kGGGGGGGDDDk",
    ".kGGGGGGDDk.",
    "..kGGGGDDk..",
    "...kGGDDk...",
    "....kDDk....",
    ".....kk.....",
], _paleta(k=(11, 61, 30), G=(65, 205, 112), L=(168, 240, 192), D=(23, 153, 74)))

DIAMANTE = ([
    "............",
    "...kkkkkk...",
    "..kLLCCCCk..",
    ".kLLCCCCCCk.",
    "kLCCCCCCCDDk",
    "kkkkkkkkkkkk",
    ".kCCCCCCCDk.",
    "..kCCCCCDk..",
    "...kCCCDk...",
    "....kCDk....",
    ".....kk.....",
    "............",
], _paleta(k=(11, 58, 58), C=(77, 232, 224), L=(201, 255, 249), D=(26, 167, 160)))

LIBRO = ([
    ".kkkkkkkkkk.",
    "kBBBBBBBBBWk",
    "kBLLLLLLLBWk",
    "kBBBBBBBBBWk",
    "kBBYYYYYBBWk",
    "kBBBBBBBBBWk",
    "kBBBBBBBBBWk",
    "kBBBBBBBBBWk",
    "kBBBBBBBBBWk",
    "kkkkkkkkkkWk",
    ".kWWWWWWWWWk",
    "..kkkkkkkkk.",
], _paleta(k=(43, 24, 12), B=(139, 74, 43), L=(171, 104, 66), Y=(231, 196, 106), W=(242, 239, 230)))

_LINGOTE = [
    "............",
    "............",
    "............",
    "...kkkkkk...",
    "..kLLLLLLk..",
    ".kLMMMMMMDk.",
    "kMMMMMMMMDDk",
    "kMMMMMMMDDDk",
    "kkkkkkkkkkkk",
    "............",
    "............",
    "............",
]
ORO = (_LINGOTE, _paleta(k=(90, 66, 6), L=(255, 243, 160), M=(245, 213, 59), D=(199, 154, 30)))
HIERRO = (_LINGOTE, _paleta(k=(58, 58, 58), L=(255, 255, 255), M=(216, 216, 216), D=(156, 156, 156)))
#los tres primeros del ranking
#los iconos pueden ser una textura de Minetest (con su dibujo propio por si falta) o un
#dibujo propio, como la esmeralda, que Minetest no tiene
TROFEOS = {1: ("default_diamond", DIAMANTE), 2: ("default_gold_ingot", ORO),
           3: ("default_steel_ingot", HIERRO)}
#el icono de cada dato del perfil
ICONOS_DATOS = {"reputación": ESMERALDA, "mensajes": ("default_book", LIBRO),
                "trivia": ("default_diamond", DIAMANTE), "gracias": ("default_gold_ingot", ORO)}

#el gatito de Bigotes, por si no se puede descargar su foto de perfil
GATO = ([
    "..DO........OD..",
    "..OEO......OEO..",
    ".OOOODOOOODOOOO.",
    ".OOODOODDOODOOO.",
    ".OOOOOOOOOOOOOO.",
    ".OOGKGOOOOGKGOO.",
    ".OOGKGOOOOGKGOO.",
    ".DOOOOOOOOOOOOD.",
    ".OOOOWWPPWWOOOO.",
    ".OOOWWWWWWWWOOO.",
    ".DOOOWWWWWWOOOD.",
    ".OOOOOOOOOOOOOO.",
    "..OOOOOOOOOOOO..",
], _paleta(O=(227, 154, 59), D=(168, 100, 31), E=(242, 167, 181), W=(247, 238, 220),
           G=(98, 217, 95), K=(22, 22, 22), P=(240, 136, 156)))


def _icono(lienzo: Image.Image, icono, x: int, y: int, pixel: int) -> None:
    """Dibuja un icono en un hueco de 12 x pixel de lado."""
    #textura de Minetest: se amplía a un múltiplo de sus 16 píxeles y se centra en el hueco
    if isinstance(icono[0], str):
        textura = _textura(icono[0])
        if textura is not None:
            hueco = 12 * pixel
            veces = max(1, round(hueco / 16))
            imagen = _ampliar(textura, 16 * veces)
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
def _textura(nombre: str) -> Image.Image | None:
    """Una textura de Minetest (ver recursos/texturas/CREDITOS.md), o None si no está."""
    try:
        with Image.open(os.path.join(TEXTURAS, f"{nombre}.png")) as archivo:
            return archivo.convert("RGBA")
    except OSError:
        return None


def _ampliar(textura: Image.Image, tamano: int) -> Image.Image:
    #sin suavizar, para que los píxeles se vean como en el juego
    return textura.resize((tamano, tamano), Image.Resampling.NEAREST)


#minerales que a veces aparecen dentro de la piedra, con su probabilidad
_MINERALES = (("default_mineral_iron", 0.09), ("default_mineral_gold", 0.05),
              ("default_mineral_diamond", 0.03))


def _bloque_textura(tipo: str, tamano: int, semilla: int) -> Image.Image | None:
    """El bloque hecho con las texturas de Minetest. None si falta alguna."""
    tierra = _textura("default_dirt")
    if tipo == "hierba":
        #en Minetest el lateral de la hierba es una capa que va encima de la tierra
        capa = _textura("default_grass_side")
        if tierra is None or capa is None:
            return None
        return _ampliar(Image.alpha_composite(tierra, capa), tamano)
    if tipo == "tierra":
        return _ampliar(tierra, tamano) if tierra is not None else None
    piedra = _textura("default_stone")
    if piedra is None:
        return None
    azar = random.Random(semilla).random()
    acumulado = 0.0
    for mineral, probabilidad in _MINERALES:
        acumulado += probabilidad
        capa = _textura(mineral)
        if azar < acumulado and capa is not None:
            piedra = Image.alpha_composite(piedra, capa)
            break
    return _ampliar(piedra, tamano)


def _suelo(lienzo: Image.Image, y: int, tamano: int = 40, oscurecer: float = 0.45) -> None:
    """Una fila de hierba en y, y debajo tierra y piedra hasta el final, oscurecidas para que lo
    que se ponga encima se lea bien."""
    capas = Image.new("RGB", (lienzo.width, lienzo.height - y))
    tipos = ("hierba", "tierra", "piedra")
    for fila in range(0, capas.height, tamano):
        tipo = "hierba" if fila == 0 else ("tierra" if fila < tamano * 3 else "piedra")
        for x in range(0, capas.width, tamano):
            #semilla fija para cada posición: el suelo sale siempre igual
            semilla = x * 7919 + fila * 104729 + tipos.index(tipo)
            bloque = _bloque_textura(tipo, tamano, semilla) or _bloque(tipo, tamano, semilla)
            capas.paste(bloque.convert("RGB"), (x, fila))
    if oscurecer:
        sombra = Image.new("RGB", capas.size, (12, 8, 6))
        debajo = capas.crop((0, tamano, capas.width, capas.height))
        debajo = Image.blend(debajo, sombra.crop((0, 0, debajo.width, debajo.height)), oscurecer)
        capas.paste(debajo, (0, tamano))
    lienzo.paste(capas, (0, y))


def _cielo(lienzo: Image.Image, alto: int, nubes=((70, 34, 150), (560, 56, 200), (860, 22, 120))) -> None:
    """Cielo azul en franjas, con nubes cuadradas como las de Minecraft (x, y, ancho de cada una)."""
    dibujo = ImageDraw.Draw(lienzo)
    arriba, abajo = (104, 160, 255), (172, 207, 255)
    franjas = 8
    for i in range(franjas):
        t = i / (franjas - 1)
        color = tuple(round(a + (b - a) * t) for a, b in zip(arriba, abajo, strict=True))
        dibujo.rectangle([0, i * alto // franjas, lienzo.width, (i + 1) * alto // franjas], fill=color)
    for x, y, ancho in nubes:
        dibujo.rectangle([x, y, x + ancho, y + 24], fill=(242, 247, 255))
        dibujo.rectangle([x + 24, y - 16, x + ancho - 40, y], fill=(242, 247, 255))


def _panel(dibujo: ImageDraw.ImageDraw, caja, estilo=PANEL, borde: int = 4) -> None:
    """Un recuadro con relieve, como el inventario (o hundido, como una casilla)."""
    x0, y0, x1, y1 = caja
    relleno, luz, sombra = estilo
    dibujo.rectangle([x0 - borde, y0 - borde, x1 + borde, y1 + borde], fill=(0, 0, 0))
    dibujo.rectangle([x0, y0, x1, y1], fill=sombra)
    dibujo.rectangle([x0, y0, x1 - borde, y1 - borde], fill=luz)
    dibujo.rectangle([x0 + borde, y0 + borde, x1 - borde, y1 - borde], fill=relleno)


def _texto_con_sombra(dibujo, xy, texto, fuente, color=BLANCO, sombra=SOMBRA_BLANCO, desplazamiento=4,
                      anchor="ls") -> None:
    """Texto con la sombra dura de los letreros de Minecraft."""
    x, y = xy
    dibujo.text((x + desplazamiento, y + desplazamiento), texto, font=fuente, fill=sombra, anchor=anchor)
    dibujo.text((x, y), texto, font=fuente, fill=color, anchor=anchor)


def _texto_con_contorno(dibujo, xy, texto, fuente, color, contorno, grosor=3, anchor="ls") -> None:
    """Texto con contorno, como el número de nivel de la barra de experiencia."""
    x, y = xy
    for dx in (-grosor, 0, grosor):
        for dy in (-grosor, 0, grosor):
            if dx or dy:
                dibujo.text((x + dx, y + dy), texto, font=fuente, fill=contorno, anchor=anchor)
    dibujo.text((x, y), texto, font=fuente, fill=color, anchor=anchor)


# ---------- fotos y nombres ----------

@lru_cache(maxsize=32)
def _fuente(familia: str, peso: int, tamano: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(os.path.join(RECURSOS, f"{familia}-{peso}.ttf"), tamano)
    except OSError:
        #si falta la fuente, la de Pillow (fea, pero no rompe nada)
        return ImageFont.load_default(tamano)


def _pixel(peso: int, tamano: int):
    return _fuente("pixelify", peso, tamano)


def _redonda(peso: int, tamano: int):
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


def _recortar(dibujo: ImageDraw.ImageDraw, texto: str, fuente, ancho: float) -> str:
    """Corta el texto con "…" para que quepa en el ancho dado."""
    if dibujo.textlength(texto, font=fuente) <= ancho:
        return texto
    while texto and dibujo.textlength(texto + "…", font=fuente) > ancho:
        texto = texto[:-1]
    return texto.rstrip() + "…"


#colores para las fotos que faltan (se elige uno según el nombre, siempre el mismo)
_COLORES_INICIAL = [(93, 155, 55), (227, 154, 59), (77, 170, 200), (150, 108, 74), (160, 90, 200)]


def _abrir(foto: bytes | None) -> Image.Image | None:
    if not foto:
        return None
    try:
        with Image.open(io.BytesIO(foto)) as original:
            #los GIF animados: solo el primer fotograma
            original.seek(0)
            return original.convert("RGB")
    except Exception:
        return None


def _foto(foto: bytes | None, nombre: str, tamano: int) -> Image.Image:
    """La foto de perfil, cuadrada como todo en Minecraft. Si no hay, su inicial sobre un color."""
    imagen = _abrir(foto)
    if imagen is not None:
        return ImageOps.fit(imagen, (tamano, tamano), Image.Resampling.LANCZOS)
    indice = int(hashlib.md5(nombre.encode()).hexdigest(), 16) % len(_COLORES_INICIAL)
    lienzo = Image.new("RGB", (tamano, tamano), _COLORES_INICIAL[indice])
    dibujo = ImageDraw.Draw(lienzo)
    _texto_con_sombra(dibujo, (tamano / 2, tamano / 2), (nombre[:1] or "?").upper(),
                      _pixel(700, int(tamano * 0.55)), desplazamiento=max(tamano // 24, 2), anchor="mm")
    return lienzo


def _foto_en_casilla(lienzo: Image.Image, foto: Image.Image, x: int, y: int, borde: int = 4) -> None:
    """La foto dentro de una casilla hundida, como un objeto en el inventario."""
    _panel(ImageDraw.Draw(lienzo), (x - borde, y - borde, x + foto.width + borde - 1,
                                    y + foto.height + borde - 1), CASILLA, borde)
    lienzo.paste(foto, (x, y))


def _logo(lienzo: Image.Image, logo: bytes | None, x: int, y: int, tamano: int) -> None:
    """La foto de perfil de Bigotes en AltAmino; si no se pudo descargar, el gatito dibujado."""
    imagen = _abrir(logo)
    if imagen is not None:
        _foto_en_casilla(lienzo, ImageOps.fit(imagen, (tamano, tamano), Image.Resampling.LANCZOS),
                         x, y, 3)
        return
    pixel = max(tamano // 16, 1)
    _icono(lienzo, GATO, x, y + (tamano - 13 * pixel) // 2, pixel)


def _firma(lienzo: Image.Image, logo: bytes | None, margen: int) -> None:
    """Bigotes pequeño y "Bigotes · Minecraft ES" abajo a la derecha."""
    dibujo = ImageDraw.Draw(lienzo)
    fuente = _pixel(500, 24)
    texto = "Bigotes · Minecraft ES"
    ancho = dibujo.textlength(texto, font=fuente)
    y = lienzo.height - margen
    x_texto = lienzo.width - margen - ancho
    _texto_con_sombra(dibujo, (x_texto, y), texto, fuente, desplazamiento=2, anchor="lm")
    _logo(lienzo, logo, int(x_texto - 50), int(y - 18), 36)


#se dibuja a 1000 px de ancho y se reduce a 800 al guardar: en el móvil se ve igual y la
#imagen pesa un 40 % menos, así llega antes al chat
ANCHO_FINAL = 800


def _a_jpeg(lienzo: Image.Image) -> bytes:
    imagen = lienzo.convert("RGB")
    if imagen.width > ANCHO_FINAL:
        alto = round(imagen.height * ANCHO_FINAL / imagen.width)
        imagen = imagen.resize((ANCHO_FINAL, alto), Image.Resampling.LANCZOS)
    salida = io.BytesIO()
    #subsampling=0 para que el texto y los píxeles salgan nítidos
    imagen.save(salida, format="JPEG", quality=85, subsampling=0)
    return salida.getvalue()


# ---------- tarjeta de perfil ----------

#el subtítulo sobre un fondo de foto (oscurecido) va en claro
TEXTO_SOBRE_FONDO = (232, 232, 242)


def _fondo_perfil(lienzo: Image.Image, fondo: bytes | None, alto: int) -> bool:
    """Pone el fondo del perfil arriba, desenfocado y oscurecido para que el texto se lea.

    Devuelve False si no hay fondo o no se puede abrir (entonces va el cielo).
    """
    imagen = _abrir(fondo)
    if imagen is None:
        return False
    imagen = ImageOps.fit(imagen, (lienzo.width, alto), Image.Resampling.LANCZOS)
    imagen = imagen.filter(ImageFilter.GaussianBlur(5))
    imagen = Image.blend(imagen, Image.new("RGB", imagen.size, (10, 8, 20)), 0.45)
    lienzo.paste(imagen, (0, 0))
    return True


@dataclass
class DatosPerfil:
    nombre: str
    foto: bytes | None = None
    nivel: int | None = None
    #(etiqueta, valor) de cada casilla: reputación, mensajes, trivia
    datos: list[tuple[str, str]] = field(default_factory=list)
    #una línea debajo del nombre, por ejemplo "Le conozco desde el 29/11/2026"
    subtitulo: str | None = None
    #el fondo de su perfil (o la portada de su galería); si no hay, el paisaje de Minecraft
    fondo: bytes | None = None


def tarjeta_perfil(datos: DatosPerfil, logo: bytes | None = None) -> bytes:
    ancho, alto, margen = 1000, 620, 48
    altura_suelo = 320
    lienzo = Image.new("RGB", (ancho, alto))
    #arriba, el fondo de su perfil si tiene; si no, el cielo de Minecraft
    con_fondo = _fondo_perfil(lienzo, datos.fondo, altura_suelo)
    if not con_fondo:
        _cielo(lienzo, altura_suelo)
    _suelo(lienzo, altura_suelo)
    dibujo = ImageDraw.Draw(lienzo)
    nombre = nombre_dibujable(datos.nombre)

    #la foto, "de pie" sobre la hierba
    tam_foto = 200
    x_foto, y_foto = margen + 8, altura_suelo - tam_foto - 14
    _foto_en_casilla(lienzo, _foto(datos.foto, nombre, tam_foto), x_foto, y_foto, 6)

    #nombre, nivel y subtítulo en el cielo, a la derecha de la foto
    x_texto = x_foto + tam_foto + 44
    ancho_texto = ancho - x_texto - margen
    fuente_nombre = _pixel(700, 64)
    _texto_con_sombra(dibujo, (x_texto, y_foto + 62), _recortar(dibujo, nombre, fuente_nombre, ancho_texto),
                      fuente_nombre)
    y_linea = y_foto + 122
    if datos.nivel is not None:
        fuente_nivel = _redonda(900, 44)
        _texto_con_contorno(dibujo, (x_texto, y_linea), f"Nivel {datos.nivel}", fuente_nivel,
                            VERDE_XP, CONTORNO_XP)
        y_linea += 44
    if datos.subtitulo:
        fuente_sub = _redonda(800, 25)
        dibujo.text((x_texto, y_linea), _recortar(dibujo, datos.subtitulo, fuente_sub, ancho_texto),
                    font=fuente_sub, fill=TEXTO_SOBRE_FONDO if con_fondo else AZUL_NOCHE, anchor="ls")

    #el inventario con una casilla por dato
    if datos.datos:
        caja = (margen, altura_suelo + 58, ancho - margen, altura_suelo + 222)
        _panel(dibujo, caja)
        cantidad = len(datos.datos)
        #hasta 3 datos van en una fila; con más, en dos columnas, como un inventario de 2 x 2
        columnas = cantidad if cantidad <= 3 else 2
        filas = -(-cantidad // columnas)
        ancho_columna = (caja[2] - caja[0]) / columnas
        alto_fila = (caja[3] - caja[1]) / filas
        grande = filas == 1
        tam_casilla = 104 if grande else 64
        fuente_valor = _redonda(900, 48 if grande else 36)
        fuente_etiqueta = _pixel(500, 26 if grande else 22)
        for i, (etiqueta, valor) in enumerate(datos.datos):
            fila, columna = divmod(i, columnas)
            x0 = caja[0] + columna * ancho_columna + 26
            y0 = caja[1] + fila * alto_fila + (alto_fila - tam_casilla) // 2
            _panel(dibujo, (x0, y0, x0 + tam_casilla, y0 + tam_casilla), CASILLA, 4)
            icono = ICONOS_DATOS.get(etiqueta)
            if icono:
                pixel = 6 if grande else 4
                hueco = (tam_casilla - 12 * pixel) // 2
                _icono(lienzo, icono, int(x0 + hueco), int(y0 + hueco), pixel)
            x_valor = x0 + tam_casilla + 22
            espacio = ancho_columna - tam_casilla - 60
            y_valor, y_etiqueta = (52, 88) if grande else (34, 58)
            dibujo.text((x_valor, y0 + y_valor), _recortar(dibujo, valor, fuente_valor, espacio),
                        font=fuente_valor, fill=TEXTO_OSCURO, anchor="ls")
            dibujo.text((x_valor, y0 + y_etiqueta), etiqueta, font=fuente_etiqueta, fill=TEXTO_GRIS,
                        anchor="ls")

    _firma(lienzo, logo, 34)
    return _a_jpeg(lienzo)


# ---------- tarjeta del ranking ----------

@dataclass
class FilaTop:
    nombre: str
    valor: str
    #la palabra pequeña después del número: "rep", "mensajes"...
    unidad: str = ""
    foto: bytes | None = None


def tarjeta_top(titulo: str, subtitulo: str, filas: list[FilaTop], logo: bytes | None = None) -> bytes:
    ancho, margen = 1000, 52
    altura_suelo, alto_fila, hueco = 190, 86, 16
    inicio = altura_suelo + 66
    alto = inicio + len(filas) * (alto_fila + hueco) + 66
    lienzo = Image.new("RGB", (ancho, alto))
    _cielo(lienzo, altura_suelo, nubes=((640, 26, 140), (500, 150, 110)))
    _suelo(lienzo, altura_suelo)
    dibujo = ImageDraw.Draw(lienzo)

    #cabecera en el cielo: título, subtítulo y Bigotes a la derecha
    _texto_con_sombra(dibujo, (margen, 104), titulo, _pixel(700, 66))
    dibujo.text((margen, 150), subtitulo, font=_redonda(800, 28), fill=AZUL_NOCHE, anchor="ls")
    _logo(lienzo, logo, ancho - margen - 104, 44, 104)

    for i, fila in enumerate(filas):
        puesto = i + 1
        y = inicio + i * (alto_fila + hueco)
        _panel(dibujo, (margen, y, ancho - margen, y + alto_fila))
        centro_y = y + alto_fila / 2

        #los tres primeros con diamante, oro y hierro; el resto con su número
        trofeo = TROFEOS.get(puesto)
        if trofeo:
            _icono(lienzo, trofeo, margen + 22, int(centro_y - 30), 5)
        else:
            dibujo.text((margen + 52, centro_y), str(puesto), font=_redonda(900, 36),
                        fill=TEXTO_GRIS, anchor="mm")

        #foto en su casilla
        nombre = nombre_dibujable(fila.nombre)
        tam_foto = 60
        x_foto = margen + 104
        _foto_en_casilla(lienzo, _foto(fila.foto, nombre, tam_foto), x_foto, int(centro_y - tam_foto / 2), 4)

        #el número y su unidad, a la derecha
        fuente_valor = _redonda(900, 40)
        fuente_unidad = _pixel(500, 24)
        x_derecha = ancho - margen - 24
        ancho_unidad = dibujo.textlength(fila.unidad, font=fuente_unidad) if fila.unidad else 0
        if fila.unidad:
            dibujo.text((x_derecha, centro_y + 4), fila.unidad, font=fuente_unidad, fill=TEXTO_GRIS,
                        anchor="rm")
        x_valor = x_derecha - ancho_unidad - (10 if fila.unidad else 0)
        dibujo.text((x_valor, centro_y), fila.valor, font=fuente_valor, fill=TEXTO_OSCURO, anchor="rm")
        ancho_valor = dibujo.textlength(fila.valor, font=fuente_valor)

        #el nombre, cortado si no cabe
        x_nombre = x_foto + tam_foto + 26
        espacio = x_valor - ancho_valor - 24 - x_nombre
        fuente_nombre = _redonda(900, 32)
        dibujo.text((x_nombre, centro_y), _recortar(dibujo, nombre, fuente_nombre, espacio),
                    font=fuente_nombre, fill=TEXTO_OSCURO, anchor="lm")

    _firma(lienzo, logo, 32)
    return _a_jpeg(lienzo)


# ---------- tarjeta de !ship ----------

#un corazón de 12 x 11, dibujado aquí (lleno, o gris si la pareja no tiene futuro)
_CORAZON = [
    "..kkk..kkk..",
    ".kRRRkkRRRk.",
    "kRLLRRRRRRDk",
    "kRLRRRRRRRDk",
    "kRRRRRRRRRDk",
    ".kRRRRRRRDk.",
    "..kRRRRRDk..",
    "...kRRRDk...",
    "....kRDk....",
    ".....kk.....",
    "............",
]
CORAZON = (_CORAZON, _paleta(k=(60, 8, 12), R=(222, 38, 48), L=(255, 168, 168), D=(150, 18, 28)))
CORAZON_GRIS = (_CORAZON, _paleta(k=(40, 40, 40), R=(120, 120, 120), L=(190, 190, 190), D=(80, 80, 80)))
#por debajo de este porcentaje el corazón sale gris
CORAZON_ROTO = 30


@dataclass
class DatosShip:
    nombre_a: str
    nombre_b: str
    porcentaje: int
    #el nombre de la pareja (los dos nicks mezclados) y la frase según el porcentaje
    pareja: str
    frase: str
    foto_a: bytes | None = None
    foto_b: bytes | None = None


def tarjeta_ship(datos: DatosShip, logo: bytes | None = None) -> bytes:
    ancho, alto, margen = 1000, 600, 48
    altura_suelo = 330
    lienzo = Image.new("RGB", (ancho, alto))
    _cielo(lienzo, altura_suelo, nubes=((380, 30, 120), (560, 60, 160)))
    _suelo(lienzo, altura_suelo)
    dibujo = ImageDraw.Draw(lienzo)

    #las dos fotos, "de pie" sobre la hierba, una a cada lado
    tam_foto = 200
    y_foto = altura_suelo - tam_foto - 14
    nombres = (nombre_dibujable(datos.nombre_a), nombre_dibujable(datos.nombre_b))
    for x, foto, nombre in ((margen + 8, datos.foto_a, nombres[0]),
                            (ancho - margen - 8 - tam_foto, datos.foto_b, nombres[1])):
        _foto_en_casilla(lienzo, _foto(foto, nombre, tam_foto), x, y_foto, 6)

    #en medio, el corazón y el porcentaje
    centro = ancho // 2
    corazon = CORAZON if datos.porcentaje >= CORAZON_ROTO else CORAZON_GRIS
    pixel = 11
    _icono(lienzo, corazon, centro - 6 * pixel, 46, pixel)
    _texto_con_sombra(dibujo, (centro, 236), f"{datos.porcentaje}%", _redonda(900, 72), anchor="ms")
    espacio_medio = ancho - 2 * (margen + 8 + tam_foto) - 40
    fuente_pareja = _pixel(700, 34)
    _texto_con_sombra(dibujo, (centro, 290), _recortar(dibujo, datos.pareja, fuente_pareja, espacio_medio),
                      fuente_pareja, desplazamiento=3, anchor="ms")

    #abajo, en la tierra: los nombres, la barra de experiencia y la frase
    caja = (margen, altura_suelo + 40, ancho - margen, altura_suelo + 196)
    _panel(dibujo, caja)
    fuente_nombre = _redonda(900, 30)
    mitad = (caja[2] - caja[0]) / 2 - 40
    dibujo.text((caja[0] + 28, caja[1] + 44), _recortar(dibujo, nombres[0], fuente_nombre, mitad),
                font=fuente_nombre, fill=TEXTO_OSCURO, anchor="ls")
    dibujo.text((caja[2] - 28, caja[1] + 44), _recortar(dibujo, nombres[1], fuente_nombre, mitad),
                font=fuente_nombre, fill=TEXTO_OSCURO, anchor="rs")
    #la barra, como la de experiencia del juego
    barra = (caja[0] + 28, caja[1] + 62, caja[2] - 28, caja[1] + 86)
    _panel(dibujo, barra, CASILLA, 3)
    lleno = barra[0] + 3 + round((barra[2] - barra[0] - 6) * datos.porcentaje / 100)
    if lleno > barra[0] + 3:
        dibujo.rectangle((barra[0] + 3, barra[1] + 3, lleno, barra[3] - 3), fill=VERDE_XP)
    fuente_frase = _redonda(800, 26)
    dibujo.text(((caja[0] + caja[2]) / 2, caja[1] + 128),
                _recortar(dibujo, datos.frase, fuente_frase, caja[2] - caja[0] - 56),
                font=fuente_frase, fill=TEXTO_GRIS, anchor="ms")

    _firma(lienzo, logo, 34)
    return _a_jpeg(lienzo)
