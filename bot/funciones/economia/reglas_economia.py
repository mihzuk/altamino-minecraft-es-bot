"""Economía de Minecraft: materiales, lo que da cada acción y lo que se paga por cada cosa.

La moneda son las esmeraldas. Todos los números están aquí para poder ajustarlos sin tocar
la lógica.
"""

import random
import unicodedata
from dataclasses import dataclass

from bot import datos
from bot.nucleo.aleatorio import generador


@dataclass(frozen=True)
class Material:
    nombre: str
    #esmeraldas que se pagan por cada uno al venderlo
    precio: int


MATERIALES = {
    #de la mina
    "piedra": Material("Piedra", 1),
    "carbon": Material("Carbón", 2),
    "cobre": Material("Cobre", 3),
    "hierro": Material("Hierro", 5),
    "redstone": Material("Redstone", 4),
    "lapislazuli": Material("Lapislázuli", 6),
    "oro": Material("Oro", 8),
    "diamante": Material("Diamante", 25),
    #del agua
    "bacalao": Material("Bacalao", 2),
    "salmon": Material("Salmón", 3),
    "pez_globo": Material("Pez globo", 4),
    "pez_tropical": Material("Pez tropical", 5),
    "bota_vieja": Material("Bota vieja", 1),
    "libro_encantado": Material("Libro encantado", 20),
    #del bosque
    "roble": Material("Tronco de roble", 1),
    "abedul": Material("Tronco de abedul", 1),
    "abeto": Material("Tronco de abeto", 2),
    "jungla": Material("Tronco de jungla", 3),
    "acacia": Material("Tronco de acacia", 3),
    "cerezo": Material("Tronco de cerezo", 4),
    "manzana": Material("Manzana", 3),
    #de la granja (!plantar y !cosechar, en bot/funciones/granja/granja.py)
    "trigo": Material("Trigo", 4),
    "zanahoria": Material("Zanahoria", 6),
    "patata": Material("Patata", 5),
    "calabaza": Material("Calabaza", 30),
    "sandia": Material("Sandía", 20),
    #se craftean; los que valen 0 no se pueden vender
    "palo": Material("Palo", 0),
}

#los troncos: en las recetas, "tronco" vale cualquiera de ellos
TRONCOS = ("roble", "abedul", "abeto", "jungla", "acacia", "cerezo")


@dataclass(frozen=True)
class Accion:
    #segundos de espera entre una vez y la siguiente
    espera: int
    #(material, peso, mínimo, máximo): cuanto más peso, más fácil que salga
    botin: list[tuple[str, int, int, int]]
    #frase al conseguirlo; {cosas} es la lista de lo conseguido
    frases: list[str]


ACCIONES = {
    "minar": Accion(600, [
        ("piedra", 30, 3, 8), ("carbon", 25, 2, 5), ("cobre", 15, 2, 4), ("hierro", 12, 1, 3),
        ("redstone", 8, 2, 4), ("lapislazuli", 5, 1, 3), ("oro", 4, 1, 2), ("diamante", 1, 1, 1),
    ], [
        "{nombre} baja a la mina con su pico y vuelve con {cosas}",
        "{nombre} pica y pica entre la piedra y encuentra {cosas}",
        "{nombre} sigue una veta a la luz de las antorchas: {cosas}",
    ]),
    "pescar": Accion(600, [
        ("bacalao", 40, 1, 3), ("salmon", 25, 1, 2), ("pez_tropical", 10, 1, 1), ("pez_globo", 10, 1, 1),
        ("bota_vieja", 12, 1, 1), ("libro_encantado", 3, 1, 1),
    ], [
        "{nombre} lanza la caña y saca {cosas}",
        "{nombre} pesca un buen rato junto al río: {cosas}",
        "{nombre} espera a que se hunda el flotador... ¡y saca {cosas}!",
    ]),
    "talar": Accion(600, [
        ("roble", 35, 3, 6), ("abedul", 25, 3, 6), ("abeto", 15, 2, 5), ("jungla", 10, 2, 4),
        ("acacia", 8, 2, 4), ("cerezo", 4, 1, 3), ("manzana", 3, 1, 2),
    ], [
        "{nombre} tala unos árboles y consigue {cosas}",
        "{nombre} se adentra en el bosque con su hacha: {cosas}",
        "{nombre} deja el bosque un poco más despejado y se lleva {cosas}",
    ]),
}

#!diario: esmeraldas gratis una vez al día, y un poco más por cada día seguido
DIARIO_BASE = 50
DIARIO_POR_RACHA = 5
DIARIO_RACHA_MAXIMA = 10


def esmeraldas_diario(racha: int) -> int:
    """Lo que da !diario con esa racha (1 = primer día seguido)."""
    return DIARIO_BASE + DIARIO_POR_RACHA * (min(racha, DIARIO_RACHA_MAXIMA + 1) - 1)


@dataclass(frozen=True)
class Herramienta:
    nombre: str
    #la acción que mejora
    accion: str
    #cuántos materiales de más da cada vez
    extra: int = 0
    #por cuánto se multiplican las posibilidades de los materiales raros
    suerte: int = 1


HERRAMIENTAS = {
    "pico_piedra": Herramienta("Pico de piedra", "minar", extra=1),
    "pico_hierro": Herramienta("Pico de hierro", "minar", extra=1, suerte=2),
    "pico_diamante": Herramienta("Pico de diamante", "minar", extra=2, suerte=4),
    "hacha_hierro": Herramienta("Hacha de hierro", "talar", extra=2, suerte=2),
    "cana": Herramienta("Caña de pescar", "pescar", extra=1, suerte=2),
    #para los jefes (!atacar): el daño de cada espada está en bot/funciones/jefes/jefes.py
    "espada_piedra": Herramienta("Espada de piedra", "atacar"),
    "espada_hierro": Herramienta("Espada de hierro", "atacar"),
    "espada_diamante": Herramienta("Espada de diamante", "atacar"),
    "escudo": Herramienta("Escudo", "defender"),
}

#los materiales raros de cada acción, los que salen más con una buena herramienta
RAROS = {"lapislazuli", "oro", "diamante", "pez_tropical", "libro_encantado", "cerezo", "manzana"}


@dataclass(frozen=True)
class Receta:
    #lo que se gasta: {material: cantidad}; "tronco" es cualquier tronco
    ingredientes: dict[str, int]
    #lo que se consigue: materiales ({material: cantidad}) o una herramienta
    da: dict[str, int] | None = None
    herramienta: str | None = None


RECETAS = {
    "palo": Receta({"tronco": 1}, da={"palo": 4}),
    "pico_piedra": Receta({"piedra": 3, "palo": 2}, herramienta="pico_piedra"),
    "pico_hierro": Receta({"hierro": 3, "palo": 2}, herramienta="pico_hierro"),
    "pico_diamante": Receta({"diamante": 3, "palo": 2}, herramienta="pico_diamante"),
    "hacha_hierro": Receta({"hierro": 3, "palo": 2}, herramienta="hacha_hierro"),
    "cana": Receta({"palo": 3, "hierro": 1}, herramienta="cana"),
    "espada_piedra": Receta({"piedra": 2, "palo": 1}, herramienta="espada_piedra"),
    "espada_hierro": Receta({"hierro": 2, "palo": 1}, herramienta="espada_hierro"),
    "espada_diamante": Receta({"diamante": 2, "palo": 1}, herramienta="espada_diamante"),
    "escudo": Receta({"tronco": 6, "hierro": 1}, herramienta="escudo"),
}


def mejor_herramienta(accion: str, tiene: set[str]) -> str | None:
    """De las herramientas que tiene, la mejor para esa acción (la última de la lista)."""
    mejor = None
    for clave, herramienta in HERRAMIENTAS.items():
        if herramienta.accion == accion and clave in tiene:
            mejor = clave
    return mejor


def botin(accion: str, azar: random.Random | None = None,
          herramienta: str | None = None) -> dict[str, int]:
    """Lo que se consigue en una vez: uno o dos materiales distintos con su cantidad."""
    azar = generador(azar)
    mejora = HERRAMIENTAS.get(herramienta) if herramienta else None
    suerte = mejora.suerte if mejora else 1
    extra = mejora.extra if mejora else 0
    tabla = ACCIONES[accion].botin
    pesos = [peso * (suerte if material in RAROS else 1) for material, peso, _, _ in tabla]
    veces = 2 if azar.random() < 0.35 else 1
    conseguido: dict[str, int] = {}
    for material, _, minimo, maximo in azar.choices(tabla, weights=pesos, k=veces):
        conseguido[material] = conseguido.get(material, 0) + azar.randint(minimo, maximo) + extra
    return conseguido


def ingredientes_reales(receta: Receta, inventario: dict[str, int]) -> dict[str, int] | None:
    """Qué materiales concretos se gastan (el "tronco" se cambia por los troncos que tenga).

    None si no tiene suficientes."""
    gasto: dict[str, int] = {}
    for material, cantidad in receta.ingredientes.items():
        if material != "tronco":
            if inventario.get(material, 0) < cantidad:
                return None
            gasto[material] = cantidad
            continue
        #primero los troncos de los que más tiene
        falta = cantidad
        for tronco in sorted(TRONCOS, key=lambda t: -inventario.get(t, 0)):
            usar = min(falta, inventario.get(tronco, 0))
            if usar:
                gasto[tronco] = gasto.get(tronco, 0) + usar
                falta -= usar
        if falta:
            return None
    return gasto


#tienda: cosas que se compran con esmeraldas y salen en el perfil
@dataclass(frozen=True)
class Articulo:
    nombre: str
    precio: int
    #"titulo", "mascota", "fondo" (un paisaje de bot/dibujo/escenas.py) o "marco" (de
    #bot/dibujo/marcos.py); la clave de un fondo es "fondo_" + la escena, y la de un marco,
    #"marco_" + el marco
    tipo: str
    #si es True no se vende: se gana (por ejemplo, el título del reto semanal); se_gana dice cómo
    exclusivo: bool = False
    se_gana: str = ""
    #el mundo del que es (un paisaje del Nether solo tiene sentido en Minecraft); sin mundo, en todos
    mundo: str | None = None

    def hay_en(self, tema) -> bool:
        """Si se vende (y se puede usar) en una comunidad con ese tema."""
        return self.mundo is None or self.mundo in tema.mundos

    @property
    def gratis(self) -> bool:
        """Lo tiene todo el mundo sin comprarlo (como el paisaje de siempre)."""
        return self.precio == 0 and not self.exclusivo


RETO = "en el reto semanal de construcción"
COLECCION = "completando la colección de mobs (!explorar)"
TEMPORADA = "llegando a 600 puntos en una temporada (!temporada)"
TUTORIAL = "terminando los primeros pasos (!empezar)"
DRAGON = "ayudando a vencer al Dragón del End cuando aparece como jefe (!atacar)"

TIENDA = {
    "aprendiz": Articulo("Aprendiz de aventurero", 150, "titulo"),
    "explorador": Articulo("Explorador de cuevas", 400, "titulo"),
    "domador": Articulo("Domador de monstruos", 800, "titulo"),
    "leyenda": Articulo("Leyenda viviente", 2000, "titulo"),
    #antes se vendía por 5.000; quien lo compró lo conserva (está en sus compras)
    "dragon": Articulo("Vencedor del dragón", 0, "titulo", exclusivo=True, se_gana=DRAGON),
    "arquitecto": Articulo("Artista de la semana", 0, "titulo", exclusivo=True, se_gana=RETO),
    "aventurero": Articulo("Aventurero de Bigotes", 0, "titulo", exclusivo=True, se_gana=TUTORIAL),
    "coleccionista": Articulo("Coleccionista de mobs", 0, "titulo", exclusivo=True, se_gana=COLECCION),
    "pollito": Articulo("Pollito", 100, "mascota"),
    "gato": Articulo("Gato", 300, "mascota"),
    "lobo": Articulo("Lobo", 500, "mascota"),
    "loro": Articulo("Loro", 700, "mascota"),
    "zorro": Articulo("Zorro", 1000, "mascota"),
    "axolotl": Articulo("Axolotl", 1500, "mascota"),
    #fondos de la tarjeta de perfil
    "fondo_llanura": Articulo("Llanura", 0, "fondo"),
    "fondo_cerezos": Articulo("Bosque de cerezos", 600, "fondo"),
    "fondo_desierto": Articulo("Desierto", 800, "fondo"),
    "fondo_tundra": Articulo("Tundra nevada", 1000, "fondo"),
    "fondo_oceano": Articulo("Océano", 1200, "fondo"),
    "fondo_cueva": Articulo("Cueva de cristal", 1500, "fondo"),
    "fondo_nether": Articulo("Nether", 3000, "fondo", mundo="minecraft"),
    "fondo_end": Articulo("El End", 5000, "fondo", mundo="minecraft"),
    "fondo_aurora": Articulo("Aurora boreal", 0, "fondo", exclusivo=True, se_gana=TEMPORADA),
    #marcos para la foto de la tarjeta
    "marco_piedra": Articulo("Marco de piedra", 300, "marco"),
    "marco_hierro": Articulo("Marco de hierro", 800, "marco"),
    "marco_oro": Articulo("Marco de oro", 1500, "marco"),
    "marco_diamante": Articulo("Marco brillante", 3000, "marco"),
    "marco_obsidiana": Articulo("Marco de medianoche", 6000, "marco"),
    "marco_dragon": Articulo("Marco del dragón", 0, "marco", exclusivo=True, se_gana=DRAGON),
    "marco_coleccionista": Articulo("Marco de coleccionista", 0, "marco", exclusivo=True, se_gana=COLECCION),
}

#lo que hace la mascota con !mascota
def acciones_mascota(carpeta: str | None = None) -> list[str]:
    """Lo que hace la mascota con !mascota (juegos.json del tema de la comunidad)."""
    return datos.cargar("juegos", carpeta)["acciones_mascota"]


def buscar(diccionario: dict, texto: str, tipo: str | None = None, tema=None) -> str | None:
    """La clave de un diccionario (recetas, tienda...) por su clave o por su nombre.

    Con tipo, solo entre los artículos de ese tipo, y vale escribirlo sin él: con tipo "marco",
    "oro", "marco oro" y "marco de oro" dan "marco_oro". Con el tema de la comunidad, vale también
    el nombre como se dice allí («Leyenda del Nether» en Minecraft es la «Leyenda viviente»)."""
    buscado = _normalizar(texto.strip())
    formas = {buscado}
    if tipo:
        formas |= {f"{tipo}_{buscado}", f"{tipo}_de_{buscado}"}
    for clave, valor in diccionario.items():
        if tipo and getattr(valor, "tipo", None) != tipo:
            continue
        nombre = getattr(valor, "nombre", None)
        nombres = {clave, _normalizar(nombre)} if nombre else {clave}
        if nombre and tema is not None:
            nombres.add(_normalizar(tema.adaptar(nombre)))
        if formas & nombres:
            return clave
    return None


#misiones del día: (clave, qué hay que hacer, cuántas veces, premio en esmeraldas)
MISIONES = [
    ("minar", "Mina {meta} veces", 3, 40),
    ("pescar", "Pesca {meta} veces", 2, 30),
    ("talar", "Tala {meta} veces", 2, 30),
    ("vender", "Vende por {meta} esmeraldas", 50, 40),
    ("craftear", "Craftea {meta} cosa", 1, 30),
]
#cuántas misiones hay cada día
MISIONES_AL_DIA = 3


def misiones_del_dia(user_id: str, dia: str) -> list[tuple[str, str, int, int]]:
    """Las misiones de alguien para ese día. Siempre las mismas para el mismo día."""
    azar = random.Random(f"{user_id}|{dia}")
    return azar.sample(MISIONES, MISIONES_AL_DIA)


#el mercado entre miembros
MAX_OFERTAS = 3
MAX_PRECIO = 100_000
#lo que se queda Bigotes de cada venta del mercado (en %): esas esmeraldas salen de la economía
COMISION_MERCADO = 5

#lo que cada uno puede regalar al día con !dar (en esmeraldas; los materiales cuentan por lo que
#valen al venderlos), para que no se pasen las esmeraldas de cuentas secundarias a la principal
MAX_REGALO_AL_DIA = 1000


def comision(precio: int) -> int:
    """Lo que se queda Bigotes de una venta del mercado (al menos 1 si se cobra algo)."""
    return max(1, round(precio * COMISION_MERCADO / 100)) if precio > 0 else 0


def valor(material: str, cantidad: int) -> int:
    """Lo que valen esos materiales al venderlos."""
    return MATERIALES[material].precio * cantidad


def _normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sin_tildes if not unicodedata.combining(c)).replace(" ", "_")


#lo que se puede escribir para cada material: "diamante", "diamantes", "pez globo", "tronco de roble"...
_NOMBRES: dict[str, str] = {}
for _clave, _material in MATERIALES.items():
    for _forma in (_clave, _normalizar(_material.nombre)):
        _NOMBRES[_forma] = _clave
        _NOMBRES[_forma + "s"] = _clave
        _NOMBRES[_forma + "es"] = _clave


def leer_material(texto: str) -> str | None:
    """"Diamantes" -> "diamante". None si no es un material."""
    return _NOMBRES.get(_normalizar(texto.strip()))


def describir(cosas: dict[str, int]) -> str:
    """{"diamante": 1, "carbon": 3} -> "1 Diamante y 3 Carbón"."""
    partes = [f"{cantidad} {MATERIALES[m].nombre}" for m, cantidad in cosas.items()]
    if len(partes) <= 1:
        return "".join(partes)
    return ", ".join(partes[:-1]) + " y " + partes[-1]
