"""Tarjetas como imagen para !perfil, !top y otros comandos, según el tema de la comunidad.

Aquí solo se dibuja: las funciones reciben los datos ya preparados (y las fotos en bytes) y
devuelven la imagen en JPEG. No hay red ni AltAmino, así se pueden probar solas.

Las piezas comunes (paneles, cielo, suelo, fuentes, fotos) están en piezas.py y visuales.py;
los dibujos de pixel art están en iconos.py.

Criterios de diseño:
- Lo más importante, la foto y el nombre, se ve primero y en grande.
- Contraste alto y letra grande, porque en el móvil la imagen se ve pequeña.
- En el ranking: puesto, foto, nombre y número a la derecha; los tres primeros con diamante,
  oro y hierro.
"""

from dataclasses import dataclass, field

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from bot.dibujo import marcos, visuales
from bot.dibujo.iconos import CORAZON, CORAZON_GRIS
from bot.dibujo.piezas import (
    AZUL_NOCHE,
    CASILLA,
    CONTORNO_XP,
    TEXTO_GRIS,
    TEXTO_OSCURO,
    VERDE_XP,
    a_jpeg,
    abrir,
    dibujar_icono,
    firma,
    foto_cuadrada,
    foto_en_casilla,
    fuente_pixel,
    fuente_redonda,
    logo_bigotes,
    recortar,
    texto_con_contorno,
    texto_con_sombra,
)
from bot.dibujo.piezas import nombre_dibujable as nombre_dibujable

# ---------- tarjeta de perfil ----------

#el subtítulo sobre un fondo de foto (oscurecido) va en claro
TEXTO_SOBRE_FONDO = (232, 232, 242)


def _fondo_perfil(lienzo: Image.Image, fondo: bytes | None, alto: int) -> bool:
    """Pone el fondo del perfil arriba, desenfocado y oscurecido para que el texto se lea.

    Devuelve False si no hay fondo o no se puede abrir (entonces va el cielo).
    """
    imagen = abrir(fondo)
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
    #el fondo de su perfil (o la portada de su galería); si no hay, el del tema de la comunidad
    fondo: bytes | None = None
    #lo comprado en la tienda: un paisaje de escenas.py (va antes que el fondo de su perfil;
    #"llanura" es el paisaje de siempre) y un marco de marcos.py para la foto
    escena: str | None = None
    marco: str | None = None
    #los iconos de sus insignias (de iconos.py), arriba a la derecha
    insignias: list = field(default_factory=list)
    #la cara de su mob favorito, en la esquina de la foto
    favorito: tuple | None = None
    #el tema visual de la comunidad
    tema: str = "minecraft"


def _cielo_y_suelo(lienzo: Image.Image, datos: DatosPerfil, alto: int) -> bool:
    """El paisaje de arriba. Devuelve True si es oscuro (entonces el texto va en claro)."""
    if datos.escena is not None:
        if datos.escena == "llanura":
            return visuales.dibujar_fondo(lienzo, datos.tema, alto)
        return visuales.dibujar_fondo(lienzo, datos.tema, alto, datos.escena, permitir_escena=True)
    if _fondo_perfil(lienzo, datos.fondo, alto):
        return True
    return visuales.dibujar_fondo(lienzo, datos.tema, alto)


def _insignias(lienzo: Image.Image, iconos: list, x_derecha: int, y: int, tema: str) -> None:
    """Las insignias en casillas pequeñas, de derecha a izquierda."""
    lado, hueco, pixel = 64, 14, 4
    dibujo = ImageDraw.Draw(lienzo)
    for i, icono in enumerate(reversed(iconos)):
        x = x_derecha - (i + 1) * lado - i * hueco
        visuales.panel(dibujo, (x, y, x + lado, y + lado), tema, CASILLA, 4)
        margen = (lado - 12 * pixel) // 2
        dibujar_icono(lienzo, icono, x + margen, y + margen, pixel)


def tarjeta_perfil(datos: DatosPerfil, logo: bytes | None = None) -> bytes:
    ancho, alto, margen = 1000, 620, 48
    altura_suelo = 320
    lienzo = Image.new("RGB", (ancho, alto))
    oscuro = _cielo_y_suelo(lienzo, datos, altura_suelo)
    dibujo = ImageDraw.Draw(lienzo)
    nombre = nombre_dibujable(datos.nombre)

    #la foto, "de pie" sobre la hierba, en su marco o en una casilla del inventario
    tam_foto = 200
    x_foto, y_foto = margen + 8, altura_suelo - tam_foto - 14
    foto = foto_cuadrada(datos.foto, nombre, tam_foto)
    if datos.marco in marcos.MARCOS:
        marcos.foto_con_marco(lienzo, foto, x_foto, y_foto, datos.marco)
    else:
        foto_en_casilla(lienzo, foto, x_foto, y_foto, 6, datos.tema, visuales.panel)
    if datos.favorito:
        #como un objeto en la mano: una casilla pequeña sobre la esquina de abajo de la foto
        lado, pixel = 76, 8
        x, y = x_foto + tam_foto - lado + 22, y_foto + tam_foto - lado + 22
        visuales.panel(dibujo, (x, y, x + lado, y + lado), datos.tema, CASILLA, 4)
        hueco = (lado - 8 * pixel) // 2
        dibujar_icono(lienzo, datos.favorito, x + hueco, y + hueco, pixel)
    if datos.insignias:
        _insignias(lienzo, datos.insignias, ancho - margen, 26, datos.tema)

    #nombre, nivel y subtítulo en el cielo, a la derecha de la foto
    x_texto = x_foto + tam_foto + 44
    ancho_texto = ancho - x_texto - margen
    fuente_nombre = visuales.fuente_titulo(datos.tema, 700, 64)
    texto_con_sombra(dibujo, (x_texto, y_foto + 62), recortar(dibujo, nombre, fuente_nombre, ancho_texto),
                      fuente_nombre)
    y_linea = y_foto + 122
    if datos.nivel is not None:
        fuente_nivel = fuente_redonda(900, 44)
        texto_con_contorno(dibujo, (x_texto, y_linea), f"Nivel {datos.nivel}", fuente_nivel,
                            VERDE_XP, CONTORNO_XP)
        y_linea += 44
    if datos.subtitulo:
        fuente_sub = fuente_redonda(800, 25)
        dibujo.text((x_texto, y_linea), recortar(dibujo, datos.subtitulo, fuente_sub, ancho_texto),
                    font=fuente_sub, fill=TEXTO_SOBRE_FONDO if oscuro else AZUL_NOCHE, anchor="ls")

    #el inventario con una casilla por dato
    if datos.datos:
        caja = (margen, altura_suelo + 58, ancho - margen, altura_suelo + 222)
        visuales.panel(dibujo, caja, datos.tema)
        cantidad = len(datos.datos)
        #hasta 3 datos van en una fila; con más, en dos columnas, como un inventario de 2 x 2
        columnas = cantidad if cantidad <= 3 else 2
        filas = -(-cantidad // columnas)
        ancho_columna = (caja[2] - caja[0]) / columnas
        alto_fila = (caja[3] - caja[1]) / filas
        grande = filas == 1
        tam_casilla = 104 if grande else 64
        fuente_valor = fuente_redonda(900, 48 if grande else 36)
        fuente_etiqueta = visuales.fuente_titulo(datos.tema, 500, 26 if grande else 22)
        for i, (etiqueta, valor) in enumerate(datos.datos):
            fila, columna = divmod(i, columnas)
            x0 = caja[0] + columna * ancho_columna + 26
            y0 = caja[1] + fila * alto_fila + (alto_fila - tam_casilla) // 2
            visuales.panel(dibujo, (x0, y0, x0 + tam_casilla, y0 + tam_casilla), datos.tema, CASILLA, 4)
            icono = visuales.icono_dato(datos.tema, etiqueta)
            if icono:
                pixel = 6 if grande else 4
                hueco = (tam_casilla - 12 * pixel) // 2
                dibujar_icono(lienzo, icono, int(x0 + hueco), int(y0 + hueco), pixel)
            x_valor = x0 + tam_casilla + 22
            espacio = ancho_columna - tam_casilla - 60
            y_valor, y_etiqueta = (52, 88) if grande else (34, 58)
            dibujo.text((x_valor, y0 + y_valor), recortar(dibujo, valor, fuente_valor, espacio),
                        font=fuente_valor, fill=TEXTO_OSCURO, anchor="ls")
            dibujo.text((x_valor, y0 + y_etiqueta), etiqueta, font=fuente_etiqueta, fill=TEXTO_GRIS,
                        anchor="ls")

    firma(lienzo, logo, 34, datos.tema, visuales.panel)
    return a_jpeg(lienzo)


# ---------- tarjeta del ranking ----------

@dataclass
class FilaTop:
    nombre: str
    valor: str
    #la palabra pequeña después del número: "rep", "mensajes"...
    unidad: str = ""
    foto: bytes | None = None


def tarjeta_top(titulo: str, subtitulo: str, filas: list[FilaTop], logo: bytes | None = None,
                tema: str = "minecraft") -> bytes:
    ancho, margen = 1000, 52
    altura_suelo, alto_fila, hueco = 190, 86, 16
    inicio = altura_suelo + 66
    alto = inicio + len(filas) * (alto_fila + hueco) + 66
    lienzo = Image.new("RGB", (ancho, alto))
    visuales.dibujar_fondo(lienzo, tema, altura_suelo)
    dibujo = ImageDraw.Draw(lienzo)

    #cabecera en el cielo: título, subtítulo y Bigotes a la derecha
    texto_con_sombra(dibujo, (margen, 104), titulo, visuales.fuente_titulo(tema, 700, 66))
    dibujo.text((margen, 150), subtitulo, font=fuente_redonda(800, 28), fill=AZUL_NOCHE, anchor="ls")
    logo_bigotes(lienzo, logo, ancho - margen - 104, 44, 104, tema)

    for i, fila in enumerate(filas):
        puesto = i + 1
        y = inicio + i * (alto_fila + hueco)
        visuales.panel(dibujo, (margen, y, ancho - margen, y + alto_fila), tema)
        centro_y = y + alto_fila / 2

        #los tres primeros con diamante, oro y hierro; el resto con su número
        trofeo = visuales.trofeo(tema, puesto)
        if trofeo:
            dibujar_icono(lienzo, trofeo, margen + 22, int(centro_y - 30), 5)
        else:
            dibujo.text((margen + 52, centro_y), str(puesto), font=fuente_redonda(900, 36),
                        fill=TEXTO_GRIS, anchor="mm")

        #foto en su casilla
        nombre = nombre_dibujable(fila.nombre)
        tam_foto = 60
        x_foto = margen + 104
        foto_en_casilla(lienzo, foto_cuadrada(fila.foto, nombre, tam_foto), x_foto,
                        int(centro_y - tam_foto / 2), 4, tema, visuales.panel)

        #el número y su unidad, a la derecha
        fuente_valor = fuente_redonda(900, 40)
        fuente_unidad = fuente_pixel(500, 24)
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
        fuente_nombre = fuente_redonda(900, 32)
        dibujo.text((x_nombre, centro_y), recortar(dibujo, nombre, fuente_nombre, espacio),
                    font=fuente_nombre, fill=TEXTO_OSCURO, anchor="lm")

    firma(lienzo, logo, 32, tema, visuales.panel)
    return a_jpeg(lienzo)


# ---------- tarjeta de !ship ----------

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
    tema: str = "minecraft"


def tarjeta_ship(datos: DatosShip, logo: bytes | None = None) -> bytes:
    ancho, alto, margen = 1000, 600, 48
    altura_suelo = 330
    lienzo = Image.new("RGB", (ancho, alto))
    visuales.dibujar_fondo(lienzo, datos.tema, altura_suelo)
    dibujo = ImageDraw.Draw(lienzo)

    #las dos fotos, "de pie" sobre la hierba, una a cada lado
    tam_foto = 200
    y_foto = altura_suelo - tam_foto - 14
    nombres = (nombre_dibujable(datos.nombre_a), nombre_dibujable(datos.nombre_b))
    for x, foto, nombre in ((margen + 8, datos.foto_a, nombres[0]),
                            (ancho - margen - 8 - tam_foto, datos.foto_b, nombres[1])):
        foto_en_casilla(lienzo, foto_cuadrada(foto, nombre, tam_foto), x, y_foto, 6, datos.tema,
                        visuales.panel)

    #en medio, el corazón y el porcentaje
    centro = ancho // 2
    corazon = CORAZON if datos.porcentaje >= CORAZON_ROTO else CORAZON_GRIS
    pixel = 11
    dibujar_icono(lienzo, corazon, centro - 6 * pixel, 46, pixel)
    texto_con_sombra(dibujo, (centro, 236), f"{datos.porcentaje}%", fuente_redonda(900, 72), anchor="ms")
    espacio_medio = ancho - 2 * (margen + 8 + tam_foto) - 40
    fuente_pareja = visuales.fuente_titulo(datos.tema, 700, 34)
    texto_con_sombra(dibujo, (centro, 290), recortar(dibujo, datos.pareja, fuente_pareja, espacio_medio),
                      fuente_pareja, desplazamiento=3, anchor="ms")

    #abajo, en la tierra: los nombres, la barra de experiencia y la frase
    caja = (margen, altura_suelo + 40, ancho - margen, altura_suelo + 196)
    visuales.panel(dibujo, caja, datos.tema)
    fuente_nombre = fuente_redonda(900, 30)
    mitad = (caja[2] - caja[0]) / 2 - 40
    dibujo.text((caja[0] + 28, caja[1] + 44), recortar(dibujo, nombres[0], fuente_nombre, mitad),
                font=fuente_nombre, fill=TEXTO_OSCURO, anchor="ls")
    dibujo.text((caja[2] - 28, caja[1] + 44), recortar(dibujo, nombres[1], fuente_nombre, mitad),
                font=fuente_nombre, fill=TEXTO_OSCURO, anchor="rs")
    #la barra, como la de experiencia del juego
    barra = (caja[0] + 28, caja[1] + 62, caja[2] - 28, caja[1] + 86)
    visuales.panel(dibujo, barra, datos.tema, CASILLA, 3)
    lleno = barra[0] + 3 + round((barra[2] - barra[0] - 6) * datos.porcentaje / 100)
    if lleno > barra[0] + 3:
        dibujo.rectangle((barra[0] + 3, barra[1] + 3, lleno, barra[3] - 3),
                         fill=visuales.acento(datos.tema))
    fuente_frase = fuente_redonda(800, 26)
    dibujo.text(((caja[0] + caja[2]) / 2, caja[1] + 128),
                recortar(dibujo, datos.frase, fuente_frase, caja[2] - caja[0] - 56),
                font=fuente_frase, fill=TEXTO_GRIS, anchor="ms")

    firma(lienzo, logo, 34, datos.tema, visuales.panel)
    return a_jpeg(lienzo)
