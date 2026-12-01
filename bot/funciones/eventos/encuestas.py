"""Encuestas: alguien pregunta, la gente vota con !votar y Bigotes cuenta los votos.

Solo en memoria: si el bot se reinicia, la encuesta en marcha se pierde.
"""

import asyncio
from dataclasses import dataclass, field

from bot.funciones.juegos.trivia import _normalizar

#segundos que dura una encuesta abierta
DURACION = 600
MIN_OPCIONES = 2
MAX_OPCIONES = 6
MAX_LARGO_PREGUNTA = 150
MAX_LARGO_OPCION = 60


@dataclass
class Encuesta:
    pregunta: str
    opciones: list[str]
    autor_id: str
    #quién ha votado qué: user_id -> número de opción (0, 1, 2...)
    votos: dict[str, int] = field(default_factory=dict)
    #la tarea que la cierra cuando se acaba el tiempo
    tarea: asyncio.Task | None = None

    def recuento(self) -> list[int]:
        cuenta = [0] * len(self.opciones)
        for opcion in self.votos.values():
            cuenta[opcion] += 1
        return cuenta


def separar_encuesta(texto: str) -> tuple[str, list[str]] | None:
    """"¿Mejor bioma? / Jungla / Desierto" -> ("¿Mejor bioma?", ["Jungla", "Desierto"]).

    None si el formato no vale: hace falta pregunta y entre 2 y 6 opciones, sin repetir.
    """
    partes = [p.strip() for p in texto.split("/")]
    if len(partes) < 1 + MIN_OPCIONES or len(partes) > 1 + MAX_OPCIONES:
        return None
    pregunta, opciones = partes[0], partes[1:]
    if not pregunta or len(pregunta) > MAX_LARGO_PREGUNTA:
        return None
    if any(not o or len(o) > MAX_LARGO_OPCION for o in opciones):
        return None
    if len({_normalizar(o) for o in opciones}) != len(opciones):
        return None
    return pregunta, opciones


def elegir_opcion(texto: str, opciones: list[str]) -> int | None:
    """"2" o "desierto" -> el número de opción (empezando en 0). None si no coincide con ninguna."""
    texto = texto.strip()
    if texto.isdigit():
        numero = int(texto)
        return numero - 1 if 1 <= numero <= len(opciones) else None
    escrito = _normalizar(texto)
    for i, opcion in enumerate(opciones):
        if escrito and escrito == _normalizar(opcion):
            return i
    return None


class GestorEncuestas:
    """Una encuesta como mucho por chat."""

    def __init__(self):
        self._activas: dict[str, Encuesta] = {}

    def activa(self, chat_id: str) -> Encuesta | None:
        return self._activas.get(chat_id)

    def crear(self, chat_id: str, pregunta: str, opciones: list[str], autor_id: str) -> Encuesta | None:
        """Abre una encuesta. None si ya había una en marcha en el chat."""
        if chat_id in self._activas:
            return None
        encuesta = Encuesta(pregunta, opciones, autor_id)
        self._activas[chat_id] = encuesta
        return encuesta

    def votar(self, chat_id: str, user_id: str, texto: str) -> int | None:
        """Apunta el voto (o lo cambia) y devuelve la opción. None si la opción no existe."""
        encuesta = self._activas.get(chat_id)
        if encuesta is None:
            return None
        opcion = elegir_opcion(texto, encuesta.opciones)
        if opcion is not None:
            encuesta.votos[user_id] = opcion
        return opcion

    def cerrar(self, chat_id: str, encuesta: Encuesta, cancelar_tarea: bool = True) -> bool:
        """Cierra la encuesta. False si ya estaba cerrada.

        Al cerrarla a mano se cancela la tarea del cierre automático. La propia tarea, al
        cerrarla por tiempo, pasa cancelar_tarea=False para no cancelarse a sí misma.
        """
        if self._activas.get(chat_id) is not encuesta:
            return False
        del self._activas[chat_id]
        if cancelar_tarea and encuesta.tarea:
            encuesta.tarea.cancel()
        return True
