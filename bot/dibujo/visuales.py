"""Fondos y superficies de las tarjetas según el tema de cada comunidad."""

from PIL import Image, ImageDraw

from bot.dibujo import escenas
from bot.dibujo.iconos import ANILLO, CORAZON, DIAMANTE, ESMERALDA, ESTRELLA, HIERRO, LIBRO, ORO
from bot.dibujo.piezas import cielo, fuente_pixel, fuente_redonda, suelo
from bot.dibujo.piezas import panel as panel_minecraft

_ESCENAS_MINECRAFT = frozenset({"cerezos", "desierto", "tundra", "oceano", "cueva", "nether", "aurora", "end"})
_ESCENAS_SONIC = frozenset({"green_hill", "espacio", "crisis_city"})


def dibujar_fondo(lienzo: Image.Image, tema: str, alto: int, escena: str | None = None,
                  permitir_escena: bool = False) -> bool:
    """Dibuja el fondo apropiado; devuelve si es oscuro y requiere texto claro."""
    if permitir_escena and escena in escenas.ESCENAS:
        return escenas.dibujar(lienzo, escena, alto).oscura
    if tema == "sonic":
        clave = escena if escena in _ESCENAS_SONIC else "green_hill"
        return escenas.dibujar(lienzo, clave, alto).oscura
    if tema == "minecraft":
        if escena in _ESCENAS_MINECRAFT:
            return escenas.dibujar(lienzo, escena, alto).oscura
        cielo(lienzo, alto)
        suelo(lienzo, alto)
        return False
    _fondo_generico(lienzo)
    return False


def _fondo_generico(lienzo: Image.Image) -> None:
    """Fondo limpio y abstracto para comunidades sin una temática de videojuego."""
    dibujo = ImageDraw.Draw(lienzo)
    alto = lienzo.height
    arriba, abajo = (232, 241, 248), (177, 201, 218)
    for y in range(alto):
        t = y / max(1, alto - 1)
        color = tuple(round(a + (b - a) * t) for a, b in zip(arriba, abajo, strict=True))
        dibujo.line((0, y, lienzo.width, y), fill=color)
    dibujo.ellipse((lienzo.width - 270, -130, lienzo.width + 80, 220), fill=(243, 247, 250))
    dibujo.ellipse((-160, alto // 3, 210, alto + 110), fill=(192, 215, 229))


def panel(dibujo: ImageDraw.ImageDraw, caja, tema: str, estilo=None, borde: int = 4) -> None:
    """Superficie de tarjeta: relieve de bloques, brillo arcade o panel neutro."""
    if tema == "minecraft":
        panel_minecraft(dibujo, caja, estilo, borde) if estilo is not None else panel_minecraft(dibujo, caja, borde=borde)
        return
    if estilo is None:
        estilo = ((236, 248, 255), (67, 174, 242), (25, 77, 148)) if tema == "sonic" else (
            (250, 252, 254), (201, 214, 224), (135, 153, 167))
    relleno, borde_color, sombra = estilo
    x0, y0, x1, y1 = (int(round(valor)) for valor in caja)
    radio = min(20, max(5, (y1 - y0) // 5))
    dibujo.rounded_rectangle((x0 + 4, y0 + 5, x1 + 4, y1 + 5), radius=radio, fill=sombra)
    dibujo.rounded_rectangle((x0, y0, x1, y1), radius=radio, fill=relleno,
                             outline=borde_color, width=max(2, borde))


def icono_dato(tema: str, etiqueta: str):
    """Icono de estadísticas sin texturas de Minecraft en otras comunidades."""
    if tema == "minecraft":
        return {"reputación": ("default_emerald", ESMERALDA),
                "mensajes": ("default_book", LIBRO), "trivia": ("default_diamond", DIAMANTE),
                "gracias": ("default_gold_ingot", ORO)}.get(etiqueta)
    if tema == "sonic":
        return {"reputación": ANILLO, "mensajes": ESTRELLA, "trivia": ANILLO, "gracias": CORAZON}.get(etiqueta)
    return {"reputación": ESTRELLA, "mensajes": ESTRELLA, "trivia": ESTRELLA, "gracias": CORAZON}.get(etiqueta)


def trofeo(tema: str, puesto: int):
    if tema == "minecraft":
        return {1: ("default_diamond", DIAMANTE), 2: ("default_gold_ingot", ORO),
                3: ("default_steel_ingot", HIERRO)}.get(puesto)
    if tema == "sonic":
        return {1: ANILLO, 2: ESTRELLA, 3: CORAZON}.get(puesto)
    return None


def acento(tema: str) -> tuple[int, int, int]:
    return (128, 255, 32) if tema == "minecraft" else ((32, 132, 240) if tema == "sonic" else (96, 132, 160))


def fuente_titulo(tema: str, peso: int, tamano: int):
    """Mantiene tipografía pixel solo en Minecraft; usa formas redondas en los otros temas."""
    return fuente_pixel(peso, tamano) if tema == "minecraft" else fuente_redonda(peso, tamano)
