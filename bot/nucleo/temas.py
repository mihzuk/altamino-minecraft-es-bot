"""Los temas: de qué va cada comunidad (Minecraft, Sonic...) y cómo se adapta Bigotes a ella.

Bigotes es el mismo gato en todas las comunidades, pero habla de lo que toca en cada una. Cada
comunidad elige su tema con !config tema, y el tema decide:

- La moneda: esmeraldas en Minecraft, anillos en Sonic. Los textos se escriben siempre con
  «esmeraldas» y adaptar() los cambia al enviarlos, con el género bien puesto («las esmeraldas
  ganadas» -> «los anillos ganados»). Así no hay que duplicar cada texto.
- Otras palabras de su mundo: «Minecraft» -> «Sonic», «creeper» -> «badnik».
- Qué comandos y secciones de !ayuda no tiene (en Sonic no hay !nether ni colección de mobs).
- Sus datos: si existe bot/datos/<tema>/trivia.json, se usa en vez de bot/datos/trivia.json.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field

#el tema de siempre: el de los textos y los datos tal como están escritos
BASE = "minecraft"


@dataclass(frozen=True)
class Tema:
    clave: str
    #el nombre que se ve (!config, el blog)
    nombre: str
    #la moneda en singular y plural, y si es masculina (para cambiar «las» por «los»). Sin
    #moneda, la de los textos (esmeraldas)
    moneda: tuple[str, str] | None = None
    moneda_masculina: bool = False
    #otras palabras de su mundo: (como está escrita, cómo se dice aquí). Enteras, y nunca dentro
    #de un comando (!creeper sigue siendo !creeper)
    palabras: tuple[tuple[str, str], ...] = ()
    #comandos (sin el !) y secciones de !ayuda que no hay en esta comunidad
    sin_comandos: frozenset[str] = frozenset()
    sin_secciones: frozenset[str] = frozenset()
    #otros nombres para un comando: anillos -> esmeraldas
    alias: dict[str, str] = field(default_factory=dict)

    @property
    def carpeta(self) -> str | None:
        """La carpeta de sus datos dentro de bot/datos (None: los de siempre)."""
        return None if self.clave == BASE else self.clave

    def tiene(self, comando: str) -> bool:
        """Si el comando (sin el !, y con o sin lo que va detrás) existe en esta comunidad."""
        return comando.split(" ")[0].lstrip("!") not in self.sin_comandos

    def comando(self, nombre: str) -> str:
        """El comando de verdad de un alias (!anillos es !esmeraldas)."""
        return self.alias.get(nombre, nombre)

    def adaptar(self, texto: str) -> str:
        """El texto con la moneda y las palabras de esta comunidad."""
        if self.moneda:
            texto = _cambiar_moneda(texto, *self.moneda, self.moneda_masculina)
        for palabra, cambio in self.palabras:
            texto = re.sub(rf"(?<![!\w-]){re.escape(palabra)}(?!\w)", _cambiar_por(cambio), texto,
                           flags=re.IGNORECASE)
        return texto


def _cambiar_por(cambio: str) -> Callable[[re.Match[str]], str]:
    """Lo que pone re.sub en cada palabra encontrada: el cambio, con sus mayúsculas."""
    return lambda m: _como(m.group(0), cambio)


#los determinantes femeninos que acompañan a «esmeralda» y cómo quedan con una moneda masculina
_MASCULINOS = {
    "la": "el", "las": "los", "una": "un", "unas": "unos", "esa": "ese", "esas": "esos",
    "esta": "este", "estas": "estos", "cuánta": "cuánto", "cuántas": "cuántos", "cuanta": "cuanto",
    "cuantas": "cuantos", "tanta": "tanto", "tantas": "tantos", "mucha": "mucho", "muchas": "muchos",
    "poca": "poco", "pocas": "pocos", "toda": "todo", "todas": "todos", "ninguna": "ningún",
    "alguna": "algún", "algunas": "algunos", "otra": "otro", "otras": "otros", "nuevas": "nuevos",
}
_DETERMINANTE = re.compile(
    r"\b(" + "|".join(sorted(_MASCULINOS, key=len, reverse=True)) + r")"
    #entre medias puede ir un posesivo y una cantidad: «todas tus esmeraldas», «unas 50 esmeraldas»
    r"(\s+(?:(?:tus|sus|mis|las)\s+)?(?:[\d.,]+\s+)?)(esmeraldas?)\b",
    re.IGNORECASE,
)
#los participios que van detrás: «esmeraldas ganadas»
_PARTICIPIO = re.compile(
    r"\b(esmeraldas?)(\s+)(ganad|apostad|regalad|gastad|perdid|guardad|juntad|recibid|pagad|"
    r"robad|conseguid|acumulad|donad|repartid)a(s?)\b",
    re.IGNORECASE,
)
_MONEDA = re.compile(r"\besmeralda(s?)\b", re.IGNORECASE)


def _como(original: str, nuevo: str) -> str:
    """nuevo con las mayúsculas de original (ESMERALDAS -> ANILLOS, Esmeraldas -> Anillos)."""
    if original.isupper() and len(original) > 1:
        return nuevo.upper()
    if original[:1].isupper():
        return nuevo[:1].upper() + nuevo[1:]
    return nuevo


def _cambiar_moneda(texto: str, singular: str, plural: str, masculina: bool) -> str:
    if masculina:
        texto = _DETERMINANTE.sub(
            lambda m: _como(m.group(1), _MASCULINOS[m.group(1).lower()]) + m.group(2) + m.group(3), texto)
        texto = _PARTICIPIO.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}o{m.group(4)}", texto)
    return _MONEDA.sub(lambda m: _como(m.group(0), plural if m.group(1) else singular), texto)


MINECRAFT = Tema(BASE, "Minecraft")

#lo que es solo de Minecraft: sus servidores y coordenadas, la economía de materiales (minar,
#craftear, la granja, las expediciones), la colección de mobs, los jefes, el gatito (se le da
#pescado), el reto de construcción y los avisos de versiones de Minecraft
_SOLO_MINECRAFT = frozenset({
    "server", "wiki", "nether", "superficie", "creeper",
    "minar", "pescar", "talar", "granja", "plantar", "cosechar", "expedicion", "elegir",
    "inventario", "bolsa", "vender", "recetas", "craftear", "misiones", "mercado",
    "explorar", "coleccion", "mob", "liberar", "intercambiar", "favorito", "adivina", "top-coleccion",
    "gatito", "alimentar", "jugar", "cepillar",
    "atacar", "jefe", "top-jefes",
    "desafio", "entregar", "entregas", "votarreto",
    "novedades",
})

SONIC = Tema(
    "sonic", "Sonic",
    moneda=("anillo", "anillos"),
    moneda_masculina=True,
    palabras=(("Minecraft", "Sonic"), ("creepers", "badniks"), ("creeper", "badnik")),
    sin_comandos=_SOLO_MINECRAFT,
    sin_secciones=frozenset({"coleccion", "bigotes", "jefes"}),
    alias={"anillos": "esmeraldas", "top-anillos": "top-esmeraldas"},
)

TEMAS: dict[str, Tema] = {t.clave: t for t in (MINECRAFT, SONIC)}


def de(ajustes) -> Tema:
    """El tema de unos ajustes (los de una comunidad). Sin ajustes, el de siempre."""
    if ajustes is None:
        return MINECRAFT
    return TEMAS.get(ajustes.valor("tema"), MINECRAFT)
