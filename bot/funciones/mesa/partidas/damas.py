"""Damas. Las piezas (m) avanzan y capturan en diagonal hacia delante; al llegar al fondo
coronan y pasan a ser damas (d), que se mueven y capturan a cualquier distancia en diagonal.
Capturar es obligatorio, y si después de una captura se puede seguir capturando, hay que seguir.

El tablero es como el del ajedrez: índice fila * 8 + columna, fila 0 abajo (blancas). Solo se
usan las casillas oscuras. Un movimiento se escribe con las casillas por las que pasa: c3d4, o
c3e5g7 para una captura doble.
"""

import re

from bot.dibujo import tableros
from bot.funciones.mesa.partidas.base import Jugada, Partida

BLANCAS, NEGRAS = 0, 1
_CASILLA = re.compile(r"[a-h][1-8]")
#movimientos seguidos sin capturas (contando los de los dos) para declarar tablas
SIN_CAPTURAS_TABLAS = 50


def _indice(nombre: str) -> int:
    return (int(nombre[1]) - 1) * 8 + "abcdefgh".index(nombre[0])


def _color(pieza: str) -> int | None:
    if pieza == ".":
        return None
    return BLANCAS if pieza.isupper() else NEGRAS


def tablero_inicial() -> list[str]:
    casillas = ["."] * 64
    for fila in range(8):
        for col in range(8):
            if (fila + col) % 2 == 0:
                if fila < 3:
                    casillas[fila * 8 + col] = "M"
                elif fila > 4:
                    casillas[fila * 8 + col] = "m"
    return casillas


class Damas(Partida):
    clave = "damas"
    nombre = "Damas"
    como_mover = "escribe las casillas por las que pasa, como c3d4 (o c3e5g7 si captura dos)"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.casillas = tablero_inicial()
        self.color = BLANCAS
        self.sin_capturas = 0
        self.ultimo: list[int] = []

    #movimientos

    def _direcciones(self, pieza: str) -> list[tuple[int, int]]:
        if pieza.upper() == "D":
            return [(1, 1), (1, -1), (-1, 1), (-1, -1)]
        avance = 1 if pieza.isupper() else -1
        return [(avance, 1), (avance, -1)]

    def _capturas_desde(self, casillas: list[str], i: int, pieza: str, capturadas: frozenset) -> list[list[int]]:
        """Todas las cadenas de captura desde i (cada una, la lista de casillas por las que pasa)."""
        fila, col = divmod(i, 8)
        dama = pieza.upper() == "D"
        cadenas = []
        for df, dc in self._direcciones(pieza):
            f, c = fila + df, col + dc
            #la dama puede llegar desde lejos; la pieza normal, solo pegada
            while dama and 0 <= f < 8 and 0 <= c < 8 and casillas[f * 8 + c] == ".":
                f, c = f + df, c + dc
            if not (0 <= f < 8 and 0 <= c < 8):
                continue
            enemiga = f * 8 + c
            color = _color(pieza)
            if color is None or _color(casillas[enemiga]) != 1 - color or enemiga in capturadas:
                continue
            f2, c2 = f + df, c + dc
            while 0 <= f2 < 8 and 0 <= c2 < 8 and casillas[f2 * 8 + c2] == ".":
                destino = f2 * 8 + c2
                copia = casillas[:]
                copia[i], copia[destino] = ".", pieza
                siguientes = self._capturas_desde(copia, destino, pieza, capturadas | {enemiga})
                if siguientes:
                    cadenas.extend([[i, *s] for s in siguientes])
                else:
                    cadenas.append([i, destino])
                if not dama:
                    break
                f2, c2 = f2 + df, c2 + dc
        return cadenas

    def movimientos(self) -> tuple[list[list[int]], list[list[int]]]:
        """(capturas, movimientos sin captura) del jugador que tiene el turno."""
        capturas, simples = [], []
        for i, pieza in enumerate(self.casillas):
            if _color(pieza) != self.color:
                continue
            capturas.extend(self._capturas_desde(self.casillas, i, pieza, frozenset()))
            fila, col = divmod(i, 8)
            for df, dc in self._direcciones(pieza):
                f, c = fila + df, col + dc
                while 0 <= f < 8 and 0 <= c < 8 and self.casillas[f * 8 + c] == ".":
                    simples.append([i, f * 8 + c])
                    if pieza.upper() != "D":
                        break
                    f, c = f + df, c + dc
        return capturas, simples

    def legales(self) -> list[list[int]]:
        capturas, simples = self.movimientos()
        #capturar es obligatorio
        return capturas or simples

    def leer(self, texto: str):
        texto = texto.strip().lower()
        if not re.fullmatch(r"([a-h][1-8][\s-]*){2,}", texto):
            return None
        return [_indice(c) for c in _CASILLA.findall(texto)]

    def aplicar(self, camino: list[int]) -> Jugada:
        capturas, simples = self.movimientos()
        if camino not in (capturas or simples):
            if capturas:
                return Jugada(False, "Ese movimiento no vale: si puedes capturar, tienes que hacerlo (y seguir "
                                     "capturando si se puede).")
            return Jugada(False, "Ese movimiento no vale.")
        pieza = self.casillas[camino[0]]
        capturo = False
        for desde, hasta in zip(camino, camino[1:], strict=False):
            #se quita la pieza enemiga que haya entre las dos casillas
            paso = 9 if (hasta - desde) % 9 == 0 else 7
            paso = paso if hasta > desde else -paso
            for entre in range(desde + paso, hasta, paso):
                if self.casillas[entre] != ".":
                    self.casillas[entre] = "."
                    capturo = True
            self.casillas[desde] = "."
            self.casillas[hasta] = pieza
        #corona al llegar al fondo
        final = camino[-1]
        if pieza == "M" and final // 8 == 7:
            self.casillas[final] = "D"
        elif pieza == "m" and final // 8 == 0:
            self.casillas[final] = "d"
        self.ultimo = camino
        self.sin_capturas = 0 if capturo else self.sin_capturas + 1
        self.color = 1 - self.color
        if not self.legales():
            return Jugada(True, terminada=True, ganador=self.jugador_actual)
        if self.sin_capturas >= SIN_CAPTURAS_TABLAS:
            return Jugada(True, terminada=True)
        return Jugada(True)

    def tablero(self) -> str:
        filas = []
        simbolo = {".": "·", "M": "○", "m": "●", "D": "◎", "d": "◉"}
        for f in range(7, -1, -1):
            filas.append(f"[C]{f + 1} " + " ".join(simbolo[self.casillas[f * 8 + c]] for c in range(8)))
        filas.append("[C]  a b c d e f g h")
        return "\n".join(filas)

    def imagen(self) -> bytes | None:
        return tableros.tablero(self.casillas, set(self.ultimo), {"M": "", "D": "D"})
