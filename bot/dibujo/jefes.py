"""La tarjeta de los jefes: al aparecer (vida llena) y al vencerlo (vida a cero y los que más
daño hicieron). Como las demás tarjetas, aquí solo se dibuja."""

from dataclasses import dataclass, field

from PIL import Image, ImageDraw

from bot.dibujo import visuales
from bot.dibujo.piezas import (
    AZUL_NOCHE,
    BLANCO,
    TEXTO_GRIS,
    TEXTO_OSCURO,
    a_jpeg,
    dibujar_icono,
    firma,
    fuente_redonda,
    nombre_dibujable,
    recortar,
    texto_con_sombra,
)

#la barra de vida, como la de los jefes del juego
ROJO_JEFE = (200, 40, 60)
ROSA_BARRA = (236, 64, 158)
FONDO_BARRA = (60, 20, 40)
TEXTO_CLARO = (232, 232, 242)
@dataclass
class DatosJefe:
    nombre: str
    icono: tuple
    #el paisaje de escenas.py
    lugar: str
    #lo de arriba: "¡Ha aparecido un jefe!", "¡Vencido!"...
    titulo: str
    vida: int
    vida_max: int
    #los que más daño hicieron: (nombre, daño ya escrito); si no hay, va el texto de abajo
    filas: list[tuple[str, str]] = field(default_factory=list)
    pie: str = ""
    tema: str = "minecraft"


def _miles(numero: int) -> str:
    return f"{numero:,}".replace(",", ".")


def tarjeta_jefe(datos: DatosJefe, logo: bytes | None = None) -> bytes:
    ancho, alto, margen = 1000, 640, 48
    altura_suelo = 340
    lienzo = Image.new("RGB", (ancho, alto))
    oscuro = visuales.dibujar_fondo(lienzo, datos.tema, altura_suelo, datos.lugar)
    dibujo = ImageDraw.Draw(lienzo)

    #la cara del jefe en grande, con borde rojo
    pixel = 26
    lado = 8 * pixel
    x, y = margen + 24, altura_suelo - lado - 30
    visuales.panel(dibujo, (x - 14, y - 14, x + lado + 14, y + lado + 14), datos.tema,
                   (ROJO_JEFE, (255, 150, 160), (90, 10, 20)), 6)
    dibujo.rectangle((x - 4, y - 4, x + lado + 4, y + lado + 4), fill=(20, 16, 24))
    dibujar_icono(lienzo, datos.icono, x, y, pixel)

    #a la derecha: el título, el nombre y la barra de vida
    x_texto = x + lado + 56
    ancho_texto = ancho - x_texto - margen
    fuente_titulo = visuales.fuente_titulo(datos.tema, 700, 28)
    titulo = datos.titulo.upper()
    largo = dibujo.textlength(titulo, font=fuente_titulo)
    visuales.panel(dibujo, (x_texto, y + 2, x_texto + largo + 36, y + 48), datos.tema,
                   (ROJO_JEFE, (255, 150, 160), (40, 0, 10)), 3)
    dibujo.text((x_texto + 18, y + 26), titulo, font=fuente_titulo, fill=BLANCO, anchor="lm")
    fuente_nombre = visuales.fuente_titulo(datos.tema, 700, 60)
    texto_con_sombra(dibujo, (x_texto, y + 126), recortar(dibujo, nombre_dibujable(datos.nombre), fuente_nombre,
                                                           ancho_texto), fuente_nombre)
    barra = (x_texto, y + 152, ancho - margen, y + 182)
    dibujo.rectangle((barra[0] - 3, barra[1] - 3, barra[2] + 3, barra[3] + 3), fill=(0, 0, 0))
    dibujo.rectangle(barra, fill=FONDO_BARRA)
    if datos.vida > 0:
        lleno = barra[0] + max(4, round((barra[2] - barra[0]) * datos.vida / max(1, datos.vida_max)))
        dibujo.rectangle((barra[0], barra[1], lleno, barra[3]), fill=ROSA_BARRA)
        dibujo.rectangle((barra[0], barra[1], lleno, barra[1] + 6), fill=(250, 150, 200))
    fuente_vida = fuente_redonda(900, 26)
    dibujo.text((x_texto, y + 214), f"Vida {_miles(datos.vida)} / {_miles(datos.vida_max)}", font=fuente_vida,
                fill=TEXTO_CLARO if oscuro else AZUL_NOCHE, anchor="ls")

    #abajo: el podio de daño o las instrucciones
    caja = (margen, altura_suelo + 44, ancho - margen, altura_suelo + 214)
    visuales.panel(dibujo, caja, datos.tema)
    if datos.filas:
        fuente_fila = fuente_redonda(900, 30)
        alto_fila = (caja[3] - caja[1] - 20) / 3
        for i, (nombre, valor) in enumerate(datos.filas[:3]):
            centro = caja[1] + 10 + alto_fila * (i + 0.5)
            medalla = visuales.trofeo(datos.tema, i + 1)
            if medalla:
                dibujar_icono(lienzo, medalla, caja[0] + 26, int(centro - 18), 3)
            else:
                dibujo.text((caja[0] + 42, centro), str(i + 1), font=fuente_fila,
                            fill=TEXTO_GRIS, anchor="mm")
            dibujo.text((caja[2] - 28, centro), valor, font=fuente_fila, fill=TEXTO_OSCURO, anchor="rm")
            espacio = caja[2] - caja[0] - 140 - dibujo.textlength(valor, font=fuente_fila)
            dibujo.text((caja[0] + 80, centro), recortar(dibujo, nombre_dibujable(nombre), fuente_fila, espacio),
                        font=fuente_fila, fill=TEXTO_OSCURO, anchor="lm")
    elif datos.pie:
        fuente_pie = fuente_redonda(900, 34)
        dibujo.text(((caja[0] + caja[2]) / 2, (caja[1] + caja[3]) / 2), datos.pie, font=fuente_pie,
                    fill=TEXTO_OSCURO, anchor="mm")

    firma(lienzo, logo, 30, datos.tema, visuales.panel)
    return a_jpeg(lienzo)
