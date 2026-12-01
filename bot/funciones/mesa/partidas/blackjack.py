"""Blackjack contra Bigotes, apostando esmeraldas. Se escribe pedir o plantarse.

Reglas de siempre: el crupier (Bigotes) pide hasta tener 17 o más; un blackjack (as y figura
con las dos primeras cartas) paga 3 a 2; el empate devuelve la apuesta. Una partida por persona
y chat, solo en memoria.
"""

import random
import time
from dataclasses import dataclass, field

PALOS = "♠♥♦♣"
VALORES = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
#una mano sin decidir durante tanto tiempo se pierde
TIEMPO_MAXIMO = 300
PEDIR = {"pedir", "pido", "carta", "otra"}
PLANTARSE = {"plantarse", "me planto", "planto", "plantar", "basta"}


def valor(mano: list[str]) -> int:
    """Lo que vale una mano: el as vale 11 o 1, lo que más convenga."""
    total, ases = 0, 0
    for carta in mano:
        figura = carta[:-1]
        if figura == "A":
            total, ases = total + 11, ases + 1
        elif figura in ("J", "Q", "K"):
            total += 10
        else:
            total += int(figura)
    while total > 21 and ases:
        total, ases = total - 10, ases - 1
    return total


def es_blackjack(mano: list[str]) -> bool:
    return len(mano) == 2 and valor(mano) == 21


@dataclass
class Mano:
    apuesta: int
    jugador: list[str] = field(default_factory=list)
    banca: list[str] = field(default_factory=list)
    mazo: list[str] = field(default_factory=list)
    empezada: float = field(default_factory=time.time)

    def robar(self) -> str:
        return self.mazo.pop()


@dataclass(frozen=True)
class Resultado:
    #"gana", "pierde", "empate" o "blackjack"
    final: str
    #cuántas esmeraldas se devuelven al jugador (incluida su apuesta)
    pago: int


class GestorBlackjack:
    def __init__(self, azar: random.Random | None = None):
        self._azar = azar or random.Random()
        self._manos: dict[tuple[str, str], Mano] = {}

    def activa(self, chat_id: str, user_id: str) -> Mano | None:
        mano = self._manos.get((chat_id, user_id))
        if mano is not None and time.time() - mano.empezada > TIEMPO_MAXIMO:
            del self._manos[(chat_id, user_id)]
            return None
        return mano

    def empezar(self, chat_id: str, user_id: str, apuesta: int) -> tuple[Mano, Resultado | None]:
        mazo = [v + p for v in VALORES for p in PALOS]
        self._azar.shuffle(mazo)
        mano = Mano(apuesta, mazo=mazo)
        mano.jugador = [mano.robar(), mano.robar()]
        mano.banca = [mano.robar(), mano.robar()]
        #si alguno tiene blackjack de salida, se acaba ya
        if es_blackjack(mano.jugador) or es_blackjack(mano.banca):
            return mano, self._resolver(mano)
        self._manos[(chat_id, user_id)] = mano
        return mano, None

    def pedir(self, chat_id: str, user_id: str) -> tuple[Mano, Resultado | None]:
        mano = self._manos[(chat_id, user_id)]
        mano.jugador.append(mano.robar())
        if valor(mano.jugador) > 21:
            del self._manos[(chat_id, user_id)]
            return mano, Resultado("pierde", 0)
        if valor(mano.jugador) == 21:
            return self.plantarse(chat_id, user_id)
        return mano, None

    def plantarse(self, chat_id: str, user_id: str) -> tuple[Mano, Resultado]:
        mano = self._manos.pop((chat_id, user_id))
        while valor(mano.banca) < 17:
            mano.banca.append(mano.robar())
        return mano, self._resolver(mano)

    @staticmethod
    def _resolver(mano: Mano) -> Resultado:
        jugador, banca = valor(mano.jugador), valor(mano.banca)
        if es_blackjack(mano.jugador) and not es_blackjack(mano.banca):
            return Resultado("blackjack", mano.apuesta + mano.apuesta * 3 // 2)
        if es_blackjack(mano.banca) and not es_blackjack(mano.jugador):
            return Resultado("pierde", 0)
        if jugador > 21:
            return Resultado("pierde", 0)
        if banca > 21 or jugador > banca:
            return Resultado("gana", mano.apuesta * 2)
        if jugador == banca:
            return Resultado("empate", mano.apuesta)
        return Resultado("pierde", 0)
