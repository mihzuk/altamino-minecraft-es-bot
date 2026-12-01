"""El marco común de los juegos de mesa: retos, turnos, tiempo límite y apuestas.

Cada juego es una clase hija de Partida que sabe leer un movimiento, aplicarlo y dibujar el
tablero. El GestorPartidas lleva una partida (o un reto pendiente) por chat, solo en memoria:
las partidas duran minutos y no merece la pena guardarlas.
"""

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

#segundos para aceptar un reto y para hacer un movimiento antes de que la partida se cierre
TIEMPO_RETO = 120
TIEMPO_TURNO = 300


@dataclass(frozen=True)
class Jugador:
    user_id: str
    nick: str | None


@dataclass
class Jugada:
    """El resultado de intentar un movimiento."""

    valida: bool
    #si no es válida, por qué (para decírselo al jugador)
    error: str | None = None
    terminada: bool = False
    #None con terminada=True es un empate
    ganador: Jugador | None = None
    #True si el turno no pasa al siguiente (por ejemplo, al robar ficha en el dominó)
    repite: bool = False


class Partida(ABC):
    #el nombre que se escribe en !reto y el que se enseña
    clave: str = ""
    nombre: str = ""
    #para el texto de ayuda: cómo se escribe un movimiento
    como_mover: str = ""
    #la comunidad donde se juega (la pone quien empieza la partida)
    com_id: str = ""

    def __init__(self, jugadores: list[Jugador], apuesta: int = 0, reloj=None):
        self.jugadores = jugadores
        self.apuesta = apuesta
        self.turno = 0
        self._reloj = reloj or time.time
        self.ultima_jugada = self._reloj()

    @property
    def jugador_actual(self) -> Jugador:
        return self.jugadores[self.turno]

    def es_de(self, user_id: str) -> bool:
        return any(j.user_id == user_id for j in self.jugadores)

    def caducada(self) -> bool:
        return self._reloj() - self.ultima_jugada > TIEMPO_TURNO

    def pasar_turno(self) -> None:
        self.turno = (self.turno + 1) % len(self.jugadores)

    def jugar(self, user_id: str, texto: str) -> Jugada | None:
        """Intenta un movimiento. None si el texto no parece un movimiento de este juego (así un
        mensaje normal en el chat no molesta) o si no es el turno de quien escribe."""
        if user_id != self.jugador_actual.user_id:
            return None
        movimiento = self.leer(texto)
        if movimiento is None:
            return None
        jugada = self.aplicar(movimiento)
        if jugada.valida:
            self.ultima_jugada = self._reloj()
            if not jugada.terminada and not jugada.repite:
                self.pasar_turno()
        return jugada

    @abstractmethod
    def leer(self, texto: str):
        """El movimiento escrito en el chat, o None si el texto no es un movimiento."""

    @abstractmethod
    def aplicar(self, movimiento) -> Jugada:
        """Aplica un movimiento de jugador_actual."""

    @abstractmethod
    def tablero(self) -> str:
        """El tablero en texto."""

    def preparar(self, db, com_id) -> None:
        """Se llama al empezar la partida, por si el juego necesita datos de la base de datos. La
        mayoría no necesita nada."""
        return None

    def imagen(self) -> bytes | None:
        """El tablero como imagen, si el juego la tiene (si no, se usa el texto)."""
        return None

    def privado(self, jugador: Jugador) -> str | None:
        """Lo que solo debe ver ese jugador (sus fichas o sus cartas), por mensaje privado. None si
        el juego no tiene nada oculto."""
        return None

    def aviso(self) -> str:
        """Algo que decir en el turno (por ejemplo, "¡Jaque!")."""
        return ""


@dataclass
class Reto:
    juego: type[Partida]
    retador: Jugador
    retado: Jugador
    apuesta: int
    creado: float = field(default_factory=time.time)


class GestorPartidas:
    def __init__(self, reloj=None):
        self._reloj = reloj or time.time
        self._partidas: dict[str, Partida] = {}
        self._retos: dict[str, Reto] = {}

    def partida(self, chat_id: str) -> Partida | None:
        return self._partidas.get(chat_id)

    def caducadas(self) -> list[tuple[str, Partida]]:
        """Las partidas en las que alguien lleva demasiado sin mover. Se quitan al devolverlas: quien
        tenía el turno pierde (la vigilancia lo anuncia y reparte la apuesta)."""
        fuera = [(chat, p) for chat, p in self._partidas.items() if p.caducada()]
        for chat, _ in fuera:
            del self._partidas[chat]
        return fuera

    def ocupado(self, chat_id: str) -> bool:
        return self.partida(chat_id) is not None or self.reto(chat_id) is not None

    def retar(self, chat_id: str, juego: type[Partida], retador: Jugador, retado: Jugador, apuesta: int) -> Reto:
        reto = Reto(juego, retador, retado, apuesta, self._reloj())
        self._retos[chat_id] = reto
        return reto

    def reto(self, chat_id: str) -> Reto | None:
        reto = self._retos.get(chat_id)
        if reto is not None and self._reloj() - reto.creado > TIEMPO_RETO:
            del self._retos[chat_id]
            return None
        return reto

    def quitar_reto(self, chat_id: str) -> Reto | None:
        return self._retos.pop(chat_id, None) if self.reto(chat_id) else None

    def empezar(self, chat_id: str, partida: Partida) -> Partida:
        self._retos.pop(chat_id, None)
        self._partidas[chat_id] = partida
        return partida

    def terminar(self, chat_id: str) -> Partida | None:
        return self._partidas.pop(chat_id, None)

    def jugando_por_privado(self) -> set[str]:
        """Quién está ahora en una partida que le manda cosas por privado (fichas, cartas): de
        sus chats privados con Bigotes no hay que salir."""
        return {j.user_id for p in self._partidas.values() if not p.caducada()
                for j in p.jugadores if p.privado(j) is not None}
