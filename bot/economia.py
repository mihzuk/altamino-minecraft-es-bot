"""Economía de Minecraft: materiales, lo que da cada acción y lo que se paga por cada cosa.

La moneda son las esmeraldas. Todos los números están aquí para poder ajustarlos sin tocar
la lógica.
"""

import random
import unicodedata
from dataclasses import dataclass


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
    azar = azar or random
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
    #"titulo" o "mascota"
    tipo: str


TIENDA = {
    "aprendiz": Articulo("Aprendiz de minero", 150, "titulo"),
    "explorador": Articulo("Explorador de cuevas", 400, "titulo"),
    "domador": Articulo("Domador de creepers", 800, "titulo"),
    "leyenda": Articulo("Leyenda del Nether", 2000, "titulo"),
    "dragon": Articulo("Vencedor del dragón", 5000, "titulo"),
    "pollito": Articulo("Pollito", 100, "mascota"),
    "gato": Articulo("Gato", 300, "mascota"),
    "lobo": Articulo("Lobo", 500, "mascota"),
    "loro": Articulo("Loro", 700, "mascota"),
    "zorro": Articulo("Zorro", 1000, "mascota"),
    "axolotl": Articulo("Axolotl", 1500, "mascota"),
}

#lo que hace la mascota con !mascota
ACCIONES_MASCOTA = [
    "{mascota} de {nombre} da una vuelta alrededor de su dueño",
    "{mascota} de {nombre} se queda dormido al sol",
    "{mascota} de {nombre} trae un palo. Nadie sabe de dónde lo ha sacado",
    "{mascota} de {nombre} mira fijamente a un creeper hasta que se va",
    "{mascota} de {nombre} pide comida con cara de pena",
]


def buscar(diccionario: dict, texto: str) -> str | None:
    """La clave de un diccionario (recetas, tienda...) por su clave o por su nombre."""
    buscado = _normalizar(texto.strip())
    for clave, valor in diccionario.items():
        nombre = getattr(valor, "nombre", None)
        if buscado in (clave, _normalizar(nombre) if nombre else None):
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
