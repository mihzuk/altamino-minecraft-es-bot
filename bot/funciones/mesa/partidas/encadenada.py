"""Palabra encadenada: cada palabra tiene que empezar por la última letra de la anterior, sin
repetir palabras y sin jugar dos veces seguidas. Si pasa un minuto sin una palabra válida, gana
el último que acertó. Solo en memoria, una partida por chat."""

import random
import time
import unicodedata
from dataclasses import dataclass, field

TIEMPO_LIMITE = 60
INICIALES = ["creeper", "diamante", "aldeano", "obsidiana", "portal", "esmeralda", "bloque", "cofre"]


def _normalizar(palabra: str) -> str:
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", palabra.lower().replace("ñ", "\0"))
                         if not unicodedata.combining(c))
    return sin_tildes.replace("\0", "ñ")


@dataclass
class Encadenada:
    palabra: str
    usadas: set[str] = field(default_factory=set)
    ultimo_id: str | None = None
    ultimo_nick: str | None = None
    #(nick, palabras) de cada jugador
    puntos: dict[str, int] = field(default_factory=dict)
    ultima: float = field(default_factory=time.time)
    #la comunidad del chat, para avisar del final desde la vigilancia
    com_id: str = ""

    @property
    def letra(self) -> str:
        return self.palabra[-1]

    def caducada(self) -> bool:
        return time.time() - self.ultima > TIEMPO_LIMITE

    def intentar(self, user_id: str, nick: str | None, texto: str) -> str | None:
        """None si el texto no es un intento; "repetida", "mismo" (jugó el anterior) o "ok"."""
        palabra = _normalizar(texto.strip())
        if " " in palabra or len(palabra) < 3 or not palabra.isalpha() or not palabra.startswith(self.letra):
            return None
        if palabra in self.usadas:
            return "repetida"
        if user_id == self.ultimo_id:
            return "mismo"
        self.usadas.add(palabra)
        self.palabra = palabra
        self.ultimo_id, self.ultimo_nick = user_id, nick
        self.puntos[nick or ""] = self.puntos.get(nick or "", 0) + 1
        self.ultima = time.time()
        return "ok"


class GestorEncadenada:
    def __init__(self, azar: random.Random | None = None):
        self._azar = azar or random.Random()
        self._partidas: dict[str, Encadenada] = {}

    def activa(self, chat_id: str) -> Encadenada | None:
        return self._partidas.get(chat_id)

    def empezar(self, chat_id: str, com_id: str = "") -> Encadenada:
        inicial = self._azar.choice(INICIALES)
        partida = Encadenada(inicial, {inicial}, com_id=str(com_id))
        self._partidas[chat_id] = partida
        return partida

    def caducadas(self) -> list[tuple[str, Encadenada]]:
        fuera = [(chat, p) for chat, p in self._partidas.items() if p.caducada()]
        for chat, _ in fuera:
            del self._partidas[chat]
        return fuera
