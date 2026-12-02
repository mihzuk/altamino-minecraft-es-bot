"""El ahorcado con las palabras del tema de la comunidad (su palabras.json). Juega todo el chat a la vez:
cada mensaje de una sola letra cuenta como intento, y la palabra entera se prueba con !resolver."""

import random
import time
import unicodedata
from dataclasses import dataclass, field

from bot import datos

VIDAS = 6
#una partida sin intentos durante tanto tiempo se cierra
TIEMPO_MAXIMO = 600


def _sin_tildes(texto: str) -> str:
    #la ñ se queda como está
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower().replace("ñ", "\0"))
                   if not unicodedata.combining(c)).replace("\0", "ñ")


@dataclass
class Ahorcado:
    palabra: str
    vidas: int = VIDAS
    probadas: set[str] = field(default_factory=set)
    ultima: float = field(default_factory=time.time)
    #quién acertó cada letra, para el final
    aciertos: dict[str, int] = field(default_factory=dict)

    @property
    def oculta(self) -> str:
        return " ".join(c if c in self.probadas else "_" for c in self.palabra)

    @property
    def resuelta(self) -> bool:
        return all(c in self.probadas for c in self.palabra)

    @property
    def fallos(self) -> list[str]:
        return sorted(c for c in self.probadas if c not in self.palabra)

    def letra(self, letra: str, nick: str | None) -> str:
        """Prueba una letra: "repetida", "acierto" o "fallo"."""
        letra = _sin_tildes(letra)
        self.ultima = time.time()
        if letra in self.probadas:
            return "repetida"
        self.probadas.add(letra)
        if letra in self.palabra:
            self.aciertos[nick or ""] = self.aciertos.get(nick or "", 0) + 1
            return "acierto"
        self.vidas -= 1
        return "fallo"

    def resolver(self, intento: str) -> bool:
        self.ultima = time.time()
        if _sin_tildes(intento.strip()) == self.palabra:
            self.probadas.update(self.palabra)
            return True
        self.vidas -= 1
        return False


class GestorAhorcado:
    def __init__(self, azar: random.Random | None = None):
        self._azar = azar or random.Random()
        self._partidas: dict[str, Ahorcado] = {}

    def activa(self, chat_id: str) -> Ahorcado | None:
        partida = self._partidas.get(chat_id)
        if partida is not None and time.time() - partida.ultima > TIEMPO_MAXIMO:
            del self._partidas[chat_id]
            return None
        return partida

    def empezar(self, chat_id: str, carpeta: str | None = None) -> Ahorcado:
        """Un ahorcado nuevo con una palabra del tema de la comunidad."""
        palabra = _sin_tildes(self._azar.choice(datos.cargar("palabras", carpeta)["ahorcado"]))
        partida = Ahorcado(palabra)
        self._partidas[chat_id] = partida
        return partida

    def terminar(self, chat_id: str) -> None:
        self._partidas.pop(chat_id, None)


def es_letra(texto: str) -> bool:
    texto = (texto or "").strip()
    return len(texto) == 1 and (texto.isalpha())
