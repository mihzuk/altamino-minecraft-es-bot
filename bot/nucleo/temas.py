"""Los temas: de qué va cada comunidad (Minecraft, Sonic...) y cómo se adapta Bigotes a ella.

Bigotes es el mismo gato en todas las comunidades, pero habla de lo que toca en cada una. Cada
comunidad elige su tema con !config tema. Un tema es una carpeta de bot/datos/temas con su
tema.json, así que añadir uno no necesita código (bot/datos/temas/_plantilla explica qué va en
cada archivo). Hoy hay minecraft, sonic y generico (para comunidades sin un mundo concreto):

- tema.json: su nombre, su moneda («anillos» en Sonic; si no dice, esmeraldas), otras palabras
  de su mundo («Minecraft» -> «Sonic»), alias de comandos (!anillos es !esmeraldas), los mundos
  cuyos comandos tiene, una frase para presentarse en el blog y, si quiere, el adorno entre
  párrafos de sus blogs («separador»).
- Sus datos: trivia.json, consejos.json, personalidad.txt... (ver bot/datos/__init__.py).

Los comandos no se apuntan aquí: cada uno dice su mundo donde se registra
(@comando("nether", mundo="minecraft")), y comandos.base.disponible() decide si está.

La moneda se escribe siempre «esmeraldas» en los textos; adaptar() la cambia al enviarlos, con el
género bien puesto («las esmeraldas ganadas» -> «los anillos ganados»).
"""

import json
import re
from dataclasses import dataclass, field

from bot import datos
from bot.dibujo.estilo import SEPARADOR_PARRAFO, versalitas

#el tema de siempre: el de los textos y los datos tal como están escritos
BASE = datos.TEMA_BASE
ARCHIVO = "tema.json"


@dataclass(frozen=True)
class Tema:
    clave: str
    #el nombre que se ve (!config, el blog)
    nombre: str
    #los mundos cuyos comandos tiene (los que llevan @comando(..., mundo="minecraft"))
    mundos: frozenset[str] = frozenset()
    #la moneda en singular y plural, y si es masculina (para cambiar «las» por «los»). Sin
    #moneda, la de los textos (esmeraldas)
    moneda: tuple[str, str] | None = None
    moneda_masculina: bool = False
    #otras palabras de su mundo: (como está escrita, cómo se dice aquí). Enteras, sin importar
    #las mayúsculas, y nunca dentro de un comando (!creeper sigue siendo !creeper)
    palabras: tuple[tuple[str, str], ...] = ()
    #otros nombres para un comando: anillos -> esmeraldas
    alias: dict[str, str] = field(default_factory=dict)
    #lo que tiene esta comunidad, en una frase, para la presentación del blog
    presentacion: str = ""
    #los créditos y avisos de su mundo para el blog (de quién son los datos, que no es oficial...)
    creditos: str = ""
    #el adorno entre párrafos de los blogs de Bigotes (con su código de Amino: «[C]· ⛏ ·»)
    separador: str = SEPARADOR_PARRAFO

    @property
    def carpeta(self) -> str:
        """La carpeta de sus datos: bot/datos/temas/<clave>."""
        return self.clave

    def comando(self, nombre: str) -> str:
        """El comando de verdad de un alias (!anillos es !esmeraldas)."""
        return self.alias.get(nombre, nombre)

    def adaptar(self, texto: str) -> str:
        """El texto con la moneda y las palabras de esta comunidad.

        También reconoce las versalitas de los encabezados. Algunos textos ya llegan aquí con
        ese estilo aplicado (por ejemplo, los títulos), así que buscar solo las letras normales
        dejaba escapar nombres como «Minecraft» en los temas de Sonic y genérico.
        """
        if self.moneda:
            texto = _cambiar_moneda(texto, *self.moneda, self.moneda_masculina)
        for palabra, cambio in self.palabras:
            patron = re.compile(_patron_tema(palabra), re.IGNORECASE)

            def reemplazar(m: re.Match[str], sustitucion: str = cambio) -> str:
                if any(c in _LETRAS_VERSALITAS for c in m.group(0)):
                    return versalitas(sustitucion)
                return _como(m.group(0), sustitucion)

            texto = patron.sub(reemplazar, texto)
        return texto


def _patron_tema(palabra: str) -> str:
    """Una palabra normal o escrita con las versalitas que usa estilo.encabezado()."""
    antes = r"(?<![!\w-])" if palabra[:1].isalnum() else ""
    despues = r"(?!\w)" if palabra[-1:].isalnum() else ""
    letras = []
    for caracter in palabra:
        if caracter.isalpha():
            letras.append(f"(?:{re.escape(caracter)}|{re.escape(versalitas(caracter))})")
        else:
            letras.append(re.escape(caracter))
    return antes + "".join(letras) + despues


_LETRAS_VERSALITAS = frozenset(versalitas(letra) for letra in "abcdefghijklmnopqrstuvwxyz")


def leer(clave: str, info: dict) -> Tema:
    """Un tema a partir de su tema.json."""
    moneda = info.get("moneda") or {}
    return Tema(
        clave=clave,
        nombre=info["nombre"],
        mundos=frozenset(info.get("mundos", [clave])),
        moneda=(moneda["singular"], moneda["plural"]) if moneda else None,
        moneda_masculina=bool(moneda.get("masculina")),
        palabras=tuple((de, a) for de, a in (info.get("palabras") or {}).items()),
        alias=dict(info.get("alias") or {}),
        presentacion=info.get("presentacion", ""),
        creditos=info.get("creditos", ""),
        separador=info.get("separador") or SEPARADOR_PARRAFO,
    )


def _cargar() -> dict[str, Tema]:
    """Un tema por cada carpeta de bot/datos/temas (menos la plantilla)."""
    return {nombre: leer(nombre, json.loads(datos.texto(ARCHIVO, nombre))) for nombre in datos.temas()}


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


TEMAS: dict[str, Tema] = _cargar()
MINECRAFT = TEMAS[BASE]
#el de las comunidades que no eligen ninguno: Bigotes sin un mundo concreto
GENERICO = "generico"


def de(ajustes) -> Tema:
    """El tema de unos ajustes (los de una comunidad). Si la comunidad tiene uno que ya no
    existe (se borró su carpeta), el genérico. Sin ajustes, el de siempre."""
    if ajustes is None:
        return MINECRAFT
    return TEMAS.get(ajustes.valor("tema")) or TEMAS[GENERICO]
