"""Trivia de Minecraft: Bigotes pregunta y el primero que acierta se lleva el punto."""

import asyncio
import random
import re
import time
import unicodedata
from dataclasses import dataclass, field
from functools import cache

from bot import datos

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

@cache
def preguntas(carpeta: str | None = None) -> list[tuple]:
    """Las preguntas de un tema (bot/datos/<tema>/trivia.json, o la de Minecraft):
    (pregunta, respuesta correcta, incorrectas)."""
    return [(p["pregunta"], p["correcta"], p["incorrectas"]) for p in datos.cargar("trivia", carpeta)["preguntas"]]


@cache
def categorias(carpeta: str | None = None) -> dict[str, list[tuple]]:
    """Las mismas, por categoría (en Minecraft: mobs, bloques, mundo, redstone, crafteo...)."""
    por_categoria: dict[str, list[tuple]] = {}
    for p in datos.cargar("trivia", carpeta)["preguntas"]:
        por_categoria.setdefault(p["categoria"], []).append((p["pregunta"], p["correcta"], p["incorrectas"]))
    return por_categoria


#las de Minecraft, como siempre
PREGUNTAS = preguntas()
CATEGORIAS = categorias()


@dataclass
class Partida:
    pregunta: str
    opciones: list[str]
    correcta: str
    empezo: float
    #quienes ya han respondido: solo vale el primer intento de cada uno
    intentos: set[str] = field(default_factory=set)
    #la tarea que cierra la partida cuando se acaba el tiempo
    tarea: asyncio.Task | None = None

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

    def empezar(self, chat_id: str, categoria: str | None = None, carpeta: str | None = None) -> Partida | None:
        """Empieza una partida en el chat (de una categoría, si se dice; con las preguntas del
        tema de la comunidad). None si ya había una."""
        if chat_id in self._activas:
            return None
        de_la_categoria = categorias(carpeta).get(categoria) if categoria else None
        pregunta, correcta, incorrectas = self._azar.choice(de_la_categoria or preguntas(carpeta))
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
