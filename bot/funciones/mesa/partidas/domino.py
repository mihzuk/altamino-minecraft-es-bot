"""Dominó para dos. Cada jugador recibe 7 fichas (por mensaje privado: nadie ve las del otro) y
el resto queda en el pozo. Se pone una ficha escribiendo sus números (3-5), y si encaja por los
dos lados, el lado (3-5 izquierda). Quien no puede poner roba del pozo (robar), y si el pozo está
vacío, pasa (pasar). Gana quien se queda sin fichas; si nadie puede poner, gana quien tenga menos
puntos en la mano.
"""

import random
import re
from dataclasses import dataclass

from bot.funciones.mesa.partidas.base import Jugada, Jugador, Partida

FICHAS_POR_JUGADOR = 7
_FICHA = re.compile(r"^([0-6])\s*[-|/ ]\s*([0-6])(?:\s+(izq\w*|der\w*))?$")
ROBAR = {"robar", "roba", "robo"}
PASAR = {"pasar", "paso", "pasa"}


@dataclass(frozen=True)
class Robar:
    """El jugador roba una ficha."""


@dataclass(frozen=True)
class Pasar:
    """El jugador pasa porque no puede jugar."""


@dataclass(frozen=True)
class PonerFicha:
    ficha: tuple[int, int]
    lado: str | None


Movimiento = Robar | Pasar | PonerFicha


def ficha_texto(ficha: tuple[int, int]) -> str:
    return f"[{ficha[0]}|{ficha[1]}]"


class Domino(Partida):
    clave = "domino"
    nombre = "Dominó"
    como_mover = "pon una ficha (3-5, o 3-5 izquierda), o escribe robar o pasar. Tus fichas te llegan por privado"

    def __init__(self, *args, azar: random.Random | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        azar = azar or random.Random()
        fichas = [(a, b) for a in range(7) for b in range(a, 7)]
        azar.shuffle(fichas)
        self.manos = [sorted(fichas[i * FICHAS_POR_JUGADOR:(i + 1) * FICHAS_POR_JUGADOR])
                      for i in range(len(self.jugadores))]
        self.pozo = fichas[len(self.jugadores) * FICHAS_POR_JUGADOR:]
        #la mesa: fichas puestas de izquierda a derecha, ya giradas para que encajen
        self.mesa: list[tuple[int, int]] = []
        self.pases_seguidos = 0

    @property
    def extremos(self) -> tuple[int, int] | None:
        return (self.mesa[0][0], self.mesa[-1][1]) if self.mesa else None

    def _encajes(self, ficha: tuple[int, int]) -> list[str]:
        """Por qué lados encaja una ficha: "izquierda", "derecha" o los dos (o cualquiera si la
        mesa está vacía)."""
        extremos = self.extremos
        if extremos is None:
            return ["derecha"]
        izq, der = extremos
        lados = []
        if izq in ficha:
            lados.append("izquierda")
        if der in ficha:
            lados.append("derecha")
        return lados

    def puede_poner(self, jugador: int) -> bool:
        return any(self._encajes(f) for f in self.manos[jugador])

    def leer(self, texto: str) -> Movimiento | None:
        texto = " ".join(texto.strip().lower().split())
        if texto in ROBAR:
            return Robar()
        if texto in PASAR:
            return Pasar()
        m = _FICHA.match(texto)
        if not m:
            return None
        a, b = sorted((int(m.group(1)), int(m.group(2))))
        lado = None
        if m.group(3):
            lado = "izquierda" if m.group(3).startswith("izq") else "derecha"
        return PonerFicha((a, b), lado)

    def aplicar(self, movimiento: Movimiento) -> Jugada:
        yo = self.turno
        if isinstance(movimiento, Robar):
            if self.puede_poner(yo):
                return Jugada(False, "Tienes alguna ficha que encaja: no hace falta robar.")
            if not self.pozo:
                return Jugada(False, "El pozo está vacío: escribe pasar.")
            self.manos[yo].append(self.pozo.pop())
            self.manos[yo].sort()
            #robar no pasa el turno: sigue hasta que pueda poner o el pozo se acabe
            return Jugada(True, repite=True)
        if isinstance(movimiento, Pasar):
            if self.puede_poner(yo):
                return Jugada(False, "Tienes alguna ficha que encaja: no puedes pasar.")
            if self.pozo:
                return Jugada(False, "Aún quedan fichas en el pozo: escribe robar.")
            self.pases_seguidos += 1
            #si nadie puede poner, la partida está cerrada: gana quien tenga menos puntos
            if self.pases_seguidos >= len(self.jugadores):
                return self._cerrada()
            return Jugada(True)
        ficha, lado = movimiento.ficha, movimiento.lado
        if ficha not in self.manos[yo]:
            return Jugada(False, f"No tienes la ficha {ficha_texto(ficha)}.")
        lados = self._encajes(ficha)
        if not lados:
            return Jugada(False, f"La ficha {ficha_texto(ficha)} no encaja en ningún extremo.")
        if lado is None:
            extremos = self.extremos
            if len(lados) > 1 and ficha[0] != ficha[1] and extremos and extremos[0] != extremos[1]:
                return Jugada(False, "Esa ficha encaja por los dos lados: di cuál, como 3-5 izquierda.")
            lado = lados[0]
        elif lado not in lados:
            return Jugada(False, f"Por la {lado} no encaja.")
        self._colocar(ficha, lado)
        self.manos[yo].remove(ficha)
        self.pases_seguidos = 0
        if not self.manos[yo]:
            return Jugada(True, terminada=True, ganador=self.jugadores[yo])
        return Jugada(True)

    def _colocar(self, ficha: tuple[int, int], lado: str) -> None:
        a, b = ficha
        if not self.mesa:
            self.mesa.append((a, b))
        elif lado == "izquierda":
            #por la izquierda, el número que toca la mesa va a la derecha de la ficha
            izq = self.mesa[0][0]
            self.mesa.insert(0, (a, b) if b == izq else (b, a))
        else:
            der = self.mesa[-1][1]
            self.mesa.append((a, b) if a == der else (b, a))

    def puntos(self, jugador: int) -> int:
        return sum(a + b for a, b in self.manos[jugador])

    def _cerrada(self) -> Jugada:
        puntos = [self.puntos(i) for i in range(len(self.jugadores))]
        minimo = min(puntos)
        if puntos.count(minimo) > 1:
            return Jugada(True, terminada=True)
        return Jugada(True, terminada=True, ganador=self.jugadores[puntos.index(minimo)])

    def tablero(self) -> str:
        mesa = " ".join(ficha_texto(f) for f in self.mesa) or "(vacía)"
        fichas = " · ".join(f"{j.nick or 'aventurero'}: {len(self.manos[i])} fichas"
                            for i, j in enumerate(self.jugadores))
        return f"[C]{mesa}\n[CI]{fichas} · pozo: {len(self.pozo)}"

    def privado(self, jugador: Jugador) -> str | None:
        indice = next(i for i, j in enumerate(self.jugadores) if j.user_id == jugador.user_id)
        mano = " ".join(ficha_texto(f) for f in self.manos[indice])
        extremos = f" · en la mesa: {self.extremos[0]} y {self.extremos[1]}" if self.extremos else ""
        return f"Tus fichas de dominó: {mano}{extremos}"
