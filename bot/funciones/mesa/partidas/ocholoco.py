"""Ocho loco (parecido al UNO, con baraja francesa) para dos. Cada jugador recibe 7 cartas por
mensaje privado. Se pone una carta del mismo palo o del mismo número que la de la mesa; el 8 vale
siempre y deja elegir palo. Quien no puede poner roba (robar); si ya no quedan cartas, pasa
(pasar). Gana quien se queda sin cartas.

Las cartas se escriben con el número y la inicial del palo: 7c es el 7 de corazones, jp la J de
picas. Para el 8 se añade el palo que se elige: 8p c (8 de picas, y ahora se juega a corazones).
"""

import random
import re
from dataclasses import dataclass

from bot.funciones.mesa.partidas.base import Jugada, Partida

CARTAS_POR_JUGADOR = 7
RANGOS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
#inicial del palo -> (símbolo, nombre)
PALOS = {"p": ("♠", "picas"), "c": ("♥", "corazones"), "d": ("♦", "diamantes"), "t": ("♣", "tréboles")}
_PALO_POR_NOMBRE = {"picas": "p", "corazones": "c", "diamantes": "d", "treboles": "t", "tréboles": "t",
                    **{k: k for k in PALOS}, **{v[0]: k for k, v in PALOS.items()}}
_CARTA = re.compile(r"^(10|[2-9]|[ajqk])\s*(\S+?)(?:\s+(\S+))?$")
ROBAR = {"robar", "roba", "robo"}
PASAR = {"pasar", "paso", "pasa"}


@dataclass(frozen=True)
class Robar:
    """El jugador roba una carta."""


@dataclass(frozen=True)
class Pasar:
    """El jugador pasa porque no puede jugar."""


@dataclass(frozen=True)
class PonerCarta:
    carta: tuple[str, str]
    palo_elegido: str | None


Movimiento = Robar | Pasar | PonerCarta


def carta_texto(carta: tuple[str, str]) -> str:
    return f"{carta[0]}{PALOS[carta[1]][0]}"


def leer_carta(texto: str) -> tuple[tuple[str, str], str | None] | None:
    """"7c" -> (("7", "c"), None); "8p c" -> (("8", "p"), "c"). None si no es una carta."""
    m = _CARTA.match(" ".join(texto.strip().lower().split()))
    if not m:
        return None
    palo = _PALO_POR_NOMBRE.get(m.group(2))
    if palo is None:
        return None
    elegido = _PALO_POR_NOMBRE.get(m.group(3)) if m.group(3) else None
    if m.group(3) and elegido is None:
        return None
    return (m.group(1).upper(), palo), elegido


class OchoLoco(Partida):
    clave = "ocholoco"
    nombre = "Ocho loco"
    como_mover = ("pon una carta del mismo palo o número (7c es el 7 de corazones; 8p c, un 8 que cambia a "
                  "corazones), o escribe robar o pasar. Tus cartas te llegan por privado")

    def __init__(self, *args, azar: random.Random | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        mazo = [(r, p) for r in RANGOS for p in PALOS]
        (azar or random.Random()).shuffle(mazo)
        self.manos = [mazo[i * CARTAS_POR_JUGADOR:(i + 1) * CARTAS_POR_JUGADOR] for i in range(len(self.jugadores))]
        self.mazo = mazo[len(self.jugadores) * CARTAS_POR_JUGADOR:]
        #la primera carta de la mesa no puede ser un 8
        inicial = next(i for i, c in enumerate(self.mazo) if c[0] != "8")
        self.mesa = self.mazo.pop(inicial)
        #el palo que manda ahora (cambia al poner un 8)
        self.palo = self.mesa[1]
        self.pases_seguidos = 0

    def vale(self, carta: tuple[str, str]) -> bool:
        return carta[0] == "8" or carta[1] == self.palo or carta[0] == self.mesa[0]

    def puede_poner(self, jugador: int) -> bool:
        return any(self.vale(c) for c in self.manos[jugador])

    def leer(self, texto: str) -> Movimiento | None:
        texto = " ".join(texto.strip().lower().split())
        if texto in ROBAR:
            return Robar()
        if texto in PASAR:
            return Pasar()
        leida = leer_carta(texto)
        return PonerCarta(*leida) if leida else None

    def aplicar(self, movimiento: Movimiento) -> Jugada:
        yo = self.turno
        if isinstance(movimiento, Robar):
            if not self.mazo:
                return Jugada(False, "Ya no quedan cartas: escribe pasar.")
            self.manos[yo].append(self.mazo.pop())
            return Jugada(True, repite=True)
        if isinstance(movimiento, Pasar):
            if self.puede_poner(yo):
                return Jugada(False, "Tienes alguna carta que puedes poner: no puedes pasar.")
            if self.mazo:
                return Jugada(False, "Aún quedan cartas: escribe robar.")
            self.pases_seguidos += 1
            if self.pases_seguidos >= len(self.jugadores):
                #nadie puede poner y no quedan cartas: gana quien tenga menos
                cuantas = [len(m) for m in self.manos]
                if cuantas.count(min(cuantas)) > 1:
                    return Jugada(True, terminada=True)
                return Jugada(True, terminada=True, ganador=self.jugadores[cuantas.index(min(cuantas))])
            return Jugada(True)
        carta, elegido = movimiento.carta, movimiento.palo_elegido
        if carta not in self.manos[yo]:
            return Jugada(False, f"No tienes el {carta_texto(carta)}.")
        if not self.vale(carta):
            return Jugada(False, f"El {carta_texto(carta)} no vale: tiene que ser {PALOS[self.palo][1]}, "
                                 f"un {self.mesa[0]} o un 8.")
        if carta[0] == "8" and elegido is None:
            return Jugada(False, "Con el 8 elige palo: 8p c (picas, corazones, diamantes o tréboles).")
        self.manos[yo].remove(carta)
        self.mesa = carta
        if carta[0] == "8":
            assert elegido is not None
            self.palo = elegido
        else:
            self.palo = carta[1]
        self.pases_seguidos = 0
        if not self.manos[yo]:
            return Jugada(True, terminada=True, ganador=self.jugadores[yo])
        return Jugada(True)

    def tablero(self) -> str:
        cartas = " · ".join(f"{j.nick or 'aventurero'}: {len(self.manos[i])} cartas"
                            for i, j in enumerate(self.jugadores))
        cambio = f" (se juega a {PALOS[self.palo][1]})" if self.mesa[0] == "8" else ""
        return f"[CB]En la mesa: {carta_texto(self.mesa)}{cambio}\n[CI]{cartas} · mazo: {len(self.mazo)}"

    def privado(self, jugador) -> str | None:
        indice = next(i for i, j in enumerate(self.jugadores) if j.user_id == jugador.user_id)
        mano = "  ".join(f"{carta_texto(c)} ({c[0].lower()}{c[1]})" for c in sorted(
            self.manos[indice], key=lambda c: (c[1], RANGOS.index(c[0]))))
        return f"Tus cartas del ocho loco: {mano} · en la mesa: {carta_texto(self.mesa)}"
