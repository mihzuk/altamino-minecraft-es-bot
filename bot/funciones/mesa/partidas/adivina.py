"""Adivina el mob: Bigotes enseña la cara de un mob a medias y el chat escribe su nombre. Cada
cierto tiempo da una pista más; si nadie acierta, al final dice cuál era. Solo en memoria, una
partida por chat. Las pistas y el final los manda el vigilante (revisar)."""

import random
import time
from dataclasses import dataclass, field

from bot.funciones.coleccion import coleccion

#segundos entre pistas, y cuántas hay antes de acabar
CADA_PISTA = 20
PISTAS = 2
#parte de la cara que se ve al empezar
REVELADO = 0.4
PREMIO = 15


@dataclass
class Adivinanza:
    mob: coleccion.Mob
    com_id: str
    empezada: float = field(default_factory=time.time)
    #cuántas pistas se han dado ya
    pistas: int = 0

    def acierta(self, texto: str) -> bool:
        return coleccion.buscar(texto.strip(), self.mob.tema) == self.mob


def icono_a_medias(icono: tuple, revelado: float, semilla: str) -> tuple:
    """La cara con solo una parte de sus píxeles a la vista; el resto, en sombra."""
    rejilla, colores = icono
    azar = random.Random(semilla)
    visibles = [(f, c) for f, fila in enumerate(rejilla) for c, letra in enumerate(fila) if letra != "."]
    mostrar = set(azar.sample(visibles, round(len(visibles) * revelado)))
    nueva = ["".join(letra if letra == "." or (f, c) in mostrar else "?" for c, letra in enumerate(fila))
             for f, fila in enumerate(rejilla)]
    return nueva, {**colores, "?": (70, 70, 82)}


class GestorAdivina:
    def __init__(self, reloj=None):
        self._reloj = reloj or time.time
        self._partidas: dict[str, Adivinanza] = {}

    def activa(self, chat_id: str) -> Adivinanza | None:
        return self._partidas.get(chat_id)

    def empezar(self, chat_id: str, com_id, azar: random.Random | None = None,
                carpeta: str | None = None) -> Adivinanza:
        """Una partida con un mob (o personaje) de la colección del tema de la comunidad."""
        mob, _ = coleccion.tirar(azar, carpeta=carpeta)
        partida = Adivinanza(mob, str(com_id), self._reloj())
        self._partidas[chat_id] = partida
        return partida

    def intentar(self, chat_id: str, texto: str) -> Adivinanza | None:
        """Si el texto acierta la partida de ese chat, la termina y la devuelve."""
        partida = self._partidas.get(chat_id)
        if partida is None or not partida.acierta(texto):
            return None
        del self._partidas[chat_id]
        return partida

    def revisar(self) -> list[tuple[str, Adivinanza, bool]]:
        """Lo que toca anunciar: (chat, partida, si se ha acabado). Si no se ha acabado, toca una pista."""
        avisos = []
        ahora = self._reloj()
        for chat_id, partida in list(self._partidas.items()):
            debidas = int((ahora - partida.empezada) // CADA_PISTA)
            if debidas > PISTAS:
                del self._partidas[chat_id]
                avisos.append((chat_id, partida, True))
            elif debidas > partida.pistas:
                partida.pistas = debidas
                avisos.append((chat_id, partida, False))
        return avisos
