"""Los fondos que se compran para la tarjeta de perfil: paisajes de Minecraft dibujados aquí.

Cada escena es el cielo (dos colores en franjas), unos adornos encima (sol, montañas,
árboles...) y tres capas de bloques para el suelo. Todo sale siempre igual: el azar de los
adornos usa una semilla fija por escena.

Los adornos van apagados (mezclados con el cielo) y lejos de donde va el nombre, para que el
texto de la tarjeta se siga leyendo bien.
"""

import math
import random
from collections.abc import Callable
from dataclasses import dataclass, field

from PIL import Image, ImageDraw

from bot.dibujo.piezas import cielo, mezclar, suelo

Color = tuple[int, int, int]


# ---------- bloques del suelo ----------

@dataclass(frozen=True)
class Bloque:
    """Un bloque de 8 x 8 cuadritos de colores, como las texturas de Minecraft."""

    colores: tuple[Color, ...]
    #la capa de arriba (como la hierba o la nieve sobre la tierra) y cuántas filas ocupa
    borde: tuple[Color, ...] = ()
    filas_borde: int = 0
    #motas de otro color, poco frecuentes (como los minerales en la piedra)
    motas: tuple[Color, ...] = ()
    prob_motas: float = 0.0

    def pintar(self, tamano: int, semilla: int) -> Image.Image:
        azar = random.Random(semilla)
        bloque = Image.new("RGB", (8, 8))
        for y in range(8):
            for x in range(8):
                if self.borde and (y < self.filas_borde or (y == self.filas_borde and azar.random() < 0.5)):
                    color = azar.choice(self.borde)
                elif self.motas and azar.random() < self.prob_motas:
                    color = azar.choice(self.motas)
                else:
                    color = azar.choice(self.colores)
                bloque.putpixel((x, y), color)
        return bloque.resize((tamano, tamano), Image.Resampling.NEAREST)


_TIERRA = ((134, 96, 67), (121, 85, 58), (150, 108, 74), (108, 76, 52))
_PIEDRA = ((125, 125, 125), (112, 112, 112), (138, 138, 138), (101, 101, 101))
_ARENA = ((219, 207, 163), (209, 195, 148), (228, 218, 178), (199, 186, 140))
_ARENISCA = ((216, 202, 155), (198, 182, 132), (224, 212, 170))
_NIEVE = ((250, 252, 255), (236, 242, 250), (226, 234, 246))
_NETHERRACK = ((111, 54, 52), (97, 38, 38), (128, 66, 62), (84, 32, 34))
_BASALTO = ((73, 72, 78), (60, 59, 66), (86, 85, 92))
_PIEDRA_END = ((221, 223, 165), (208, 211, 150), (232, 233, 182), (196, 198, 140))
_PIZARRA = ((80, 80, 86), (68, 68, 74), (92, 92, 98), (58, 58, 64))
_HIERBA = ((106, 170, 64), (93, 155, 55), (122, 186, 74))
#la tierra anaranjada de Green Hill y el suelo metálico de las bases de Eggman
_TIERRA_GREEN_HILL = ((196, 112, 40), (150, 84, 30), (210, 128, 54), (138, 74, 26))
_METAL = ((150, 156, 166), (132, 138, 148), (166, 172, 182), (120, 126, 136))


# ---------- adornos ----------

#cada adorno dibuja sobre el cielo: adorno(lienzo, alto_del_cielo, azar, colores_del_cielo)
Adorno = Callable[[Image.Image, int, random.Random, tuple[Color, Color]], None]


def _apagado(color: Color, cielo_: tuple[Color, Color], cuanto: float) -> Color:
    """El color mezclado con la parte de abajo del cielo, para que quede al fondo."""
    return mezclar(color, cielo_[1], cuanto)


def _sol(x: int, y: int, lado: int, color: Color, halo: Color) -> Adorno:
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        borde = lado // 6
        dibujo.rectangle((x - borde, y - borde, x + lado + borde, y + lado + borde),
                         fill=_apagado(halo, colores, 0.35))
        dibujo.rectangle((x, y, x + lado, y + lado), fill=color)
    return adorno


def _estrellas(cantidad: int, color: Color, hasta: float = 0.75) -> Adorno:
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        for _ in range(cantidad):
            x, y = azar.randrange(0, lienzo.width), azar.randrange(0, int(alto * hasta))
            lado = azar.choice((2, 3, 3, 4))
            dibujo.rectangle((x, y, x + lado, y + lado), fill=_apagado(color, colores, azar.uniform(0, 0.5)))
    return adorno


def _montanas(color: Color, alto_min: int, alto_max: int, paso: int, apagado: float,
              cumbre: Color | None = None) -> Adorno:
    """Una silueta de montañas por escalones en el horizonte (cumbre: nieve en lo alto)."""
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        relleno = _apagado(color, colores, apagado)
        altura = azar.randint(alto_min, alto_max)
        for x in range(0, lienzo.width, paso):
            altura = max(alto_min, min(alto_max, altura + azar.choice((-paso, -paso // 2, 0, paso // 2, paso))))
            dibujo.rectangle((x, alto - altura, x + paso, alto), fill=relleno)
            if cumbre and altura > (alto_min + alto_max) / 2:
                dibujo.rectangle((x, alto - altura, x + paso, alto - altura + paso // 2),
                                 fill=_apagado(cumbre, colores, apagado))
    return adorno


def _arboles(posiciones: tuple[int, ...], tronco: Color, copa: tuple[Color, ...], apagado: float,
             forma: str = "redonda") -> Adorno:
    """Árboles de bloques en el horizonte: copa redonda (cerezo) o en pico (abeto)."""
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        b = 16
        for x in posiciones:
            alto_tronco = azar.choice((3, 4)) * b
            dibujo.rectangle((x, alto - alto_tronco, x + b - 1, alto), fill=_apagado(tronco, colores, apagado))
            if forma == "pico":
                for i, ancho in enumerate((5, 4, 3, 2, 1)):
                    y = alto - alto_tronco - i * b
                    x0 = x + b // 2 - ancho * b // 2 - b // 2
                    dibujo.rectangle((x0, y - b, x0 + ancho * b, y),
                                     fill=_apagado(azar.choice(copa), colores, apagado))
                continue
            base = alto - alto_tronco
            for fila, ancho in enumerate((3, 5, 5, 3)):
                for col in range(ancho):
                    x0 = x + (col - ancho // 2) * b
                    y0 = base - (fila + 1) * b
                    dibujo.rectangle((x0, y0, x0 + b - 1, y0 + b - 1),
                                     fill=_apagado(azar.choice(copa), colores, apagado))
    return adorno


def _particulas(cantidad: int, colores_: tuple[Color, ...], lado: int, desde: float, hasta: float) -> Adorno:
    """Cuadritos sueltos: pétalos, copos de nieve o ascuas."""
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        for _ in range(cantidad):
            x = azar.randrange(0, lienzo.width)
            y = azar.randrange(int(alto * desde), int(alto * hasta))
            dibujo.rectangle((x, y, x + lado - 1, y + lado - 1), fill=azar.choice(colores_))
    return adorno


def _cactus(posiciones: tuple[int, ...], color: Color, apagado: float) -> Adorno:
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        relleno = _apagado(color, colores, apagado)
        for x in posiciones:
            altura = azar.choice((48, 64, 80))
            dibujo.rectangle((x, alto - altura, x + 15, alto), fill=relleno)
            if altura > 48:
                dibujo.rectangle((x - 16, alto - altura + 24, x - 1, alto - altura + 31), fill=relleno)
                dibujo.rectangle((x - 16, alto - altura + 8, x - 9, alto - altura + 31), fill=relleno)
    return adorno


def _mar(desde: int, agua: tuple[Color, ...], espuma: Color) -> Adorno:
    """El mar en el horizonte, desde esa altura hasta el suelo, con olas de cuadritos."""
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        y0 = alto - desde
        franja = desde // len(agua)
        for i, color in enumerate(agua):
            dibujo.rectangle((0, y0 + i * franja, lienzo.width, alto), fill=color)
        for _ in range(18):
            x, y = azar.randrange(0, lienzo.width), azar.randrange(y0 + 4, alto - 6)
            dibujo.rectangle((x, y, x + azar.choice((16, 24, 32)), y + 3), fill=espuma)
    return adorno


def _colgando(cantidad: int, color: Color, largo: tuple[int, int], apagado: float) -> Adorno:
    """Estalactitas (o caídas de lava) que bajan desde arriba, por escalones."""
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        for _ in range(cantidad):
            x = azar.randrange(0, lienzo.width, 8)
            total = azar.randint(*largo)
            ancho = azar.choice((16, 24))
            y = 0
            while y < total and ancho > 0:
                dibujo.rectangle((x, y, x + ancho - 1, y + 15), fill=_apagado(color, colores, apagado))
                x, y, ancho = x + 4, y + 16, ancho - 8 if azar.random() < 0.5 else ancho
    return adorno


def _caidas(posiciones: tuple[int, ...], color: Color, brillo: Color) -> Adorno:
    """Chorros de lava desde arriba hasta el suelo."""
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        for x in posiciones:
            dibujo.rectangle((x, 0, x + 15, alto), fill=color)
            for y in range(0, alto, 24):
                if azar.random() < 0.5:
                    dibujo.rectangle((x + 4, y, x + 11, y + 11), fill=brillo)
    return adorno


def _racimos(posiciones: tuple[tuple[int, int], ...], colores_: tuple[Color, ...], halo: Color) -> Adorno:
    """Grupos de bloques que brillan: piedra luminosa, cristales de amatista."""
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        for x, y in posiciones:
            dibujo.rectangle((x - 12, y - 12, x + 44, y + 44), fill=_apagado(halo, colores, 0.6))
            for dx in (0, 16):
                for dy in (0, 16):
                    if azar.random() < 0.8:
                        dibujo.rectangle((x + dx, y + dy, x + dx + 15, y + dy + 15), fill=azar.choice(colores_))
    return adorno


def _islas(color: Color, pilares: tuple[tuple[int, int], ...], pilar: Color, apagado: float) -> Adorno:
    """Las islas flotantes del End con sus pilares de obsidiana."""
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        for x, altura in pilares:
            dibujo.rectangle((x, alto - altura, x + 31, alto), fill=_apagado(pilar, colores, apagado))
            dibujo.rectangle((x + 8, alto - altura - 8, x + 23, alto - altura), fill=(200, 120, 230))
        for cx, cy, ancho in ((150, 90, 96), (870, 150, 72)):
            for fila in range(3):
                reduce = fila * 16
                dibujo.rectangle((cx - ancho // 2 + reduce, cy + fila * 12, cx + ancho // 2 - reduce,
                                  cy + fila * 12 + 11), fill=_apagado(color, colores, apagado))
    return adorno


def _nubes(nubes: tuple[tuple[int, int, int], ...], color: Color) -> Adorno:
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        for x, y, ancho in nubes:
            dibujo.rectangle([x, y, x + ancho, y + 24], fill=color)
            dibujo.rectangle([x + 24, y - 16, x + ancho - 40, y], fill=color)
    return adorno


def _aurora(colores_: tuple[Color, ...]) -> Adorno:
    """Cortinas de luz que ondulan en lo alto del cielo, hechas de bloques."""
    def adorno(lienzo, alto, azar, colores):
        dibujo = ImageDraw.Draw(lienzo)
        for banda, color in enumerate(colores_):
            fase = azar.uniform(0, 6.28)
            for x in range(0, lienzo.width, 16):
                y = int(14 + banda * 22 + 18 * math.sin(fase + x / 90))
                largo = azar.choice((16, 24, 32))
                dibujo.rectangle((x, y, x + 15, y + largo), fill=_apagado(color, colores, 0.55))
    return adorno


# ---------- las escenas ----------

@dataclass(frozen=True)
class Escena:
    nombre: str
    cielo: tuple[Color, Color]
    #superficie, capa media y fondo
    suelo: tuple[Bloque, Bloque, Bloque]
    adornos: tuple[Adorno, ...] = field(default_factory=tuple)
    #si es oscura, el texto de encima va en claro
    oscura: bool = False

    def bloques(self, capa: int, tamano: int, semilla: int) -> Image.Image:
        return self.suelo[capa].pintar(tamano, semilla)


ESCENAS: dict[str, Escena] = {
    "cerezos": Escena(
        "Bosque de cerezos", ((150, 186, 255), (255, 214, 232)),
        (Bloque(_TIERRA, _HIERBA, 2, ((246, 170, 205),), 0.0), Bloque(_TIERRA), Bloque(_PIEDRA)),
        (_nubes(((80, 40, 140), (620, 30, 160)), (255, 240, 248)),
         _arboles((40, 300, 470, 700, 900), (110, 60, 70), ((246, 170, 205), (232, 140, 186), (255, 196, 222)),
                  0.45),
         _particulas(40, ((255, 196, 222), (246, 170, 205)), 6, 0.3, 1.0)),
    ),
    "desierto": Escena(
        "Desierto", ((246, 178, 96), (255, 230, 170)),
        (Bloque(_ARENA), Bloque(_ARENISCA), Bloque(_PIEDRA)),
        (_sol(560, 26, 64, (255, 246, 196), (255, 220, 120)),
         _montanas((214, 170, 110), 30, 90, 32, 0.5),
         _cactus((40, 320, 610, 880), (64, 130, 52), 0.35)),
    ),
    "tundra": Escena(
        "Tundra nevada", ((150, 178, 214), (226, 236, 248)),
        (Bloque(_TIERRA, _NIEVE, 3), Bloque(_TIERRA), Bloque(_PIEDRA)),
        (_montanas((120, 132, 156), 60, 160, 40, 0.45, cumbre=(250, 252, 255)),
         _arboles((30, 290, 520, 760, 940), (74, 52, 34), ((40, 72, 52), (52, 88, 62)), 0.4, forma="pico"),
         _particulas(70, ((255, 255, 255), (232, 240, 252)), 5, 0.0, 1.0)),
    ),
    "oceano": Escena(
        "Océano", ((70, 140, 240), (180, 220, 255)),
        (Bloque(_ARENA), Bloque(_ARENA), Bloque(_ARENISCA)),
        (_sol(640, 30, 56, (255, 250, 214), (255, 236, 160)),
         _nubes(((90, 50, 130), (820, 70, 120)), (245, 250, 255)),
         _mar(34, ((40, 110, 210), (34, 96, 190)), (190, 224, 255))),
    ),
    "cueva": Escena(
        "Cueva de cristal", ((32, 32, 40), (64, 62, 76)),
        (Bloque(_PIEDRA, motas=((216, 216, 216), (240, 214, 90), (90, 220, 214)), prob_motas=0.06),
         Bloque(_PIZARRA), Bloque(_PIZARRA, motas=((180, 120, 240),), prob_motas=0.04)),
        (_colgando(22, (86, 86, 96), (32, 112), 0.0),
         _racimos(((20, 150), (330, 20), (600, 40), (940, 170)), ((178, 108, 232), (204, 150, 250), (150, 84, 210)),
                  (120, 70, 170))),
        oscura=True,
    ),
    "nether": Escena(
        "Nether", ((52, 10, 12), (122, 34, 26)),
        (Bloque(_NETHERRACK, motas=((240, 120, 40),), prob_motas=0.03), Bloque(_NETHERRACK), Bloque(_BASALTO)),
        (_racimos(((320, 0), (700, 0), (960, 40)), ((255, 220, 120), (240, 180, 70), (255, 240, 170)),
                  (200, 120, 40)),
         _caidas((8, 968), (230, 98, 20), (255, 170, 40)),
         _particulas(50, ((255, 150, 40), (255, 90, 20)), 4, 0.2, 1.0)),
        oscura=True,
    ),
    #exclusivo: se gana en la temporada (bot/funciones/temporada/temporada.py)
    "aurora": Escena(
        "Aurora boreal", ((8, 14, 34), (24, 40, 70)),
        (Bloque(_TIERRA, _NIEVE, 3), Bloque(_TIERRA), Bloque(_PIEDRA)),
        (_estrellas(90, (230, 240, 255), hasta=0.9),
         _aurora(((60, 230, 150), (80, 200, 230), (170, 110, 240))),
         _montanas((20, 26, 44), 40, 100, 40, 0.0, cumbre=(200, 210, 230)),
         _arboles((30, 290, 520, 760, 940), (30, 22, 16), ((16, 34, 28), (22, 44, 34)), 0.0, forma="pico")),
        oscura=True,
    ),
    "end": Escena(
        "El End", ((10, 6, 20), (44, 26, 62)),
        (Bloque(_PIEDRA_END), Bloque(_PIEDRA_END), Bloque(_PIEDRA_END, motas=((150, 100, 170),), prob_motas=0.02)),
        (_estrellas(120, (240, 230, 255), hasta=1.0),
         _islas((221, 223, 165), ((290, 150), (700, 110), (930, 190)), (58, 40, 84), 0.15)),
        oscura=True,
    ),
    #los de los jefes de Sonic (bot/datos/temas/sonic/jefes.json)
    "green_hill": Escena(
        "Green Hill", ((70, 150, 250), (190, 228, 255)),
        (Bloque(_TIERRA_GREEN_HILL, _HIERBA, 2), Bloque(_TIERRA_GREEN_HILL), Bloque(_TIERRA)),
        (_sol(600, 24, 60, (255, 248, 200), (255, 226, 130)),
         _nubes(((70, 40, 150), (760, 60, 130)), (250, 252, 255)),
         _mar(40, ((40, 120, 220), (34, 104, 200)), (200, 230, 255)),
         _montanas((84, 168, 62), 40, 110, 40, 0.3),
         _arboles((60, 330, 640, 900), (150, 92, 44), ((60, 170, 60), (84, 196, 74)), 0.25)),
    ),
    "espacio": Escena(
        "El espacio", ((4, 6, 22), (18, 24, 58)),
        (Bloque(_METAL, motas=((230, 60, 50), (255, 210, 70)), prob_motas=0.03), Bloque(_METAL), Bloque(_METAL)),
        (_estrellas(140, (235, 240, 255), hasta=1.0),
         _sol(680, 18, 96, (70, 130, 230), (40, 86, 190))),
        oscura=True,
    ),
    #la ciudad en llamas del futuro de Silver (Silver, Blaze e Infinite)
    "crisis_city": Escena(
        "Crisis City", ((40, 12, 16), (150, 60, 30)),
        (Bloque(_METAL, motas=((255, 140, 40),), prob_motas=0.04), Bloque(_BASALTO), Bloque(_METAL)),
        (_montanas((38, 26, 30), 50, 140, 20, 0.0),
         _particulas(70, ((255, 150, 40), (255, 90, 20)), 4, 0.2, 1.0)),
        oscura=True,
    ),
}


#los de Sonic (sus jefes y su colección): salen en las tarjetas, pero no se venden como fondo de perfil
NO_SE_VENDEN = frozenset({"green_hill", "espacio", "crisis_city"})


def dibujar(lienzo: Image.Image, clave: str, alto: int) -> Escena:
    """Dibuja la escena entera: el cielo con sus adornos hasta alto y el suelo debajo."""
    escena = ESCENAS[clave]
    cielo(lienzo, alto, nubes=(), colores=escena.cielo)
    azar = random.Random(clave)
    for adorno in escena.adornos:
        adorno(lienzo, alto, azar, escena.cielo)
    suelo(lienzo, alto, bloques=escena.bloques)
    return escena


def paisaje(lienzo: Image.Image, clave: str, alto: int) -> bool:
    """Una escena, o la llanura de siempre si la clave no es de ESCENAS. True si es oscura (el
    texto de encima va en claro)."""
    if clave in ESCENAS:
        return dibujar(lienzo, clave, alto).oscura
    cielo(lienzo, alto)
    suelo(lienzo, alto)
    return False
