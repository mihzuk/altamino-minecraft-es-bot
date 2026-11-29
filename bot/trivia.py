"""Trivia de Minecraft: Bigotes pregunta y el primero que acierta se lleva el punto."""

import random
import re
import time
import unicodedata
from dataclasses import dataclass, field

#segundos que hay para responder
TIEMPO = 30

#"a", "A)", "(b)", "c.", "opción d", "a) te ataca"...
_LETRA = re.compile(r"^\(?\s*(?:opcion\s+)?([abcd])\s*(?:[).:\-]|$)")
#palabras de relleno al principio de una respuesta: "el creeper" vale como "creeper"
_RELLENO = {"el", "la", "los", "las", "un", "una", "unos", "unas", "con", "en", "de", "del"}


def _normalizar(texto: str) -> str:
    """Minúsculas, sin tildes, sin signos y con un solo espacio entre palabras."""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )
    solo_letras = re.sub(r"[^\w\s]", " ", sin_tildes.lower())
    return " ".join(solo_letras.split())


def _sin_relleno(texto: str) -> str:
    palabras = texto.split()
    while palabras and palabras[0] in _RELLENO:
        palabras.pop(0)
    return " ".join(palabras)


def interpretar(texto: str | None, opciones: list[str]) -> int | None:
    """Qué opción ha elegido el mensaje (0 a 3), o None si no es una respuesta."""
    if not texto:
        return None
    #primero la letra, con o sin signos ni texto detrás
    minusculas = "".join(
        c for c in unicodedata.normalize("NFD", texto.strip().lower())
        if unicodedata.category(c) != "Mn"
    )
    letra = _LETRA.match(minusculas)
    if letra:
        return LETRAS.index(letra.group(1))
    #después el texto de alguna opción, sin importar mayúsculas, tildes ni el relleno
    escrito = _normalizar(texto)
    if not escrito:
        return None
    escrito_corto = _sin_relleno(escrito)
    for i, opcion in enumerate(opciones):
        if escrito_corto and escrito_corto in _formas(opcion):
            return i
    return None


def _formas(opcion: str) -> set[str]:
    """Todas las formas válidas de escribir una opción.

    "La piedra base (bedrock)" vale escrita entera, como "piedra base" o como "bedrock".
    """
    partes = [opcion]
    if "(" in opcion:
        fuera, _, dentro = opcion.partition("(")
        partes += [fuera, dentro.rstrip(")")]
    return {_sin_relleno(_normalizar(p)) for p in partes} - {""}
LETRAS = "abcd"

#(pregunta, respuesta correcta, [respuestas incorrectas])
PREGUNTAS = [
    ("¿Qué necesitas, además de diamantes y obsidiana, para fabricar una mesa de encantamientos?",
     "Un libro", ["Un lingote de oro", "Una esmeralda", "Lapislázuli"]),
    ("¿Cuántos bloques de obsidiana hacen falta como mínimo para un portal al Nether?",
     "10", ["8", "12", "14"]),
    ("¿Qué mob deja caer pólvora al morir?",
     "El creeper", ["El zombi", "El esqueleto", "La araña"]),
    ("¿En qué dimensión vive el dragón del End?",
     "En el End", ["En el Nether", "En el Mundo Normal", "En las Tierras Profundas"]),
    ("¿Con qué se domestica a un lobo?",
     "Con huesos", ["Con carne cruda", "Con trigo", "Con pescado"]),
    ("¿Con qué se domestica a un gato?",
     "Con pescado crudo", ["Con leche", "Con huesos", "Con semillas"]),
    ("¿Cuántos ojos de ender hacen falta para activar un portal del End vacío?",
     "12", ["8", "10", "16"]),
    ("¿Qué pico necesitas como mínimo para picar diamantes?",
     "De hierro", ["De piedra", "De oro", "De madera"]),
    ("¿Qué bloque no se puede romper en modo supervivencia?",
     "La piedra base (bedrock)", ["La obsidiana", "La netherita", "La piedra del End"]),
    ("¿Qué mob huye de los gatos?",
     "El creeper", ["El zombi", "El enderman", "La bruja"]),
    ("¿Qué pasa si intentas dormir en una cama en el Nether?",
     "Explota", ["Te curas", "Se hace de día", "No pasa nada"]),
    ("¿Qué mineral usan los aldeanos como moneda?",
     "Esmeraldas", ["Diamantes", "Oro", "Lapislázuli"]),
    ("¿Cuántos objetos caben en una pila normal del inventario?",
     "64", ["32", "100", "128"]),
    ("¿Qué hace un enderman si lo miras a los ojos?",
     "Te ataca", ["Huye", "Te regala un bloque", "Se teletransporta lejos"]),
    ("¿Qué necesitas para construir un gólem de hierro?",
     "4 bloques de hierro y una calabaza tallada", ["4 bloques de oro y una calabaza",
     "2 bloques de hierro y una sandía", "4 lingotes de hierro y una antorcha"]),
    ("¿Qué mob deja caer perlas de ender?",
     "El enderman", ["El ghast", "El shulker", "El blaze"]),
    ("¿Con qué ingrediente se prepara la poción de visión nocturna?",
     "Zanahoria dorada", ["Manzana dorada", "Ojo de araña", "Azúcar"]),
    ("¿En qué bioma viven las vacas champiñón?",
     "En los campos de champiñones", ["En el desierto", "En la jungla", "En la taiga"]),
    ("¿Qué mob suelta varas de blaze?",
     "El blaze", ["El ghast", "El cubo de magma", "El esqueleto wither"]),
    ("¿Qué se usa para criar ajolotes?",
     "Un cubo con pez tropical", ["Trigo", "Semillas", "Zanahorias"]),
]


@dataclass
class Partida:
    pregunta: str
    opciones: list[str]
    correcta: str
    empezo: float
    #quienes ya han respondido: solo vale el primer intento de cada uno
    intentos: set[str] = field(default_factory=set)
    #la tarea que cierra la partida cuando se acaba el tiempo
    tarea: object | None = None

    @property
    def letra_correcta(self) -> str:
        return LETRAS[self.opciones.index(self.correcta)]


class GestorTrivia:
    """Una partida como mucho por chat."""

    def __init__(self, reloj=None, azar=None):
        self._reloj = reloj or time.time
        self._azar = azar or random.Random()
        self._activas: dict[str, Partida] = {}

    def activa(self, chat_id: str) -> Partida | None:
        return self._activas.get(chat_id)

    def empezar(self, chat_id: str) -> Partida | None:
        """Empieza una partida en el chat. None si ya había una en marcha."""
        if chat_id in self._activas:
            return None
        pregunta, correcta, incorrectas = self._azar.choice(PREGUNTAS)
        opciones = [correcta, *incorrectas]
        self._azar.shuffle(opciones)
        partida = Partida(pregunta, opciones, correcta, self._reloj())
        self._activas[chat_id] = partida
        return partida

    def responder(self, chat_id: str, user_id: str, texto: str | None) -> bool | None:
        """True si acierta (y la partida termina), False si falla, None si no es una respuesta."""
        partida = self._activas.get(chat_id)
        if partida is None or not texto:
            return None
        elegida = interpretar(texto, partida.opciones)
        if elegida is None or user_id in partida.intentos:
            return None
        partida.intentos.add(user_id)
        if partida.opciones[elegida] != partida.correcta:
            return False
        del self._activas[chat_id]
        return True

    def terminar(self, chat_id: str, partida: Partida) -> bool:
        """Cierra la partida por tiempo. False si ya había terminado (alguien acertó)."""
        if self._activas.get(chat_id) is not partida:
            return False
        del self._activas[chat_id]
        return True
