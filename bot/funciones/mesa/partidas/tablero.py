"""Juegos de tablero sencillos: tres en raya y conecta 4."""

from bot.funciones.mesa.partidas.base import Jugada, Partida

FICHAS = ("✕", "◯")


class TresEnRaya(Partida):
    clave = "3raya"
    nombre = "Tres en raya"
    como_mover = "escribe el número de la casilla (1 a 9)"
    _LINEAS = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
    _VACIAS = "①②③④⑤⑥⑦⑧⑨"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.casillas: list[int | None] = [None] * 9

    def leer(self, texto: str):
        texto = texto.strip()
        return int(texto) - 1 if texto.isdigit() and 1 <= int(texto) <= 9 else None

    def aplicar(self, casilla: int) -> Jugada:
        if self.casillas[casilla] is not None:
            return Jugada(False, "Esa casilla ya está ocupada.")
        self.casillas[casilla] = self.turno
        if any(all(self.casillas[i] == self.turno for i in linea) for linea in self._LINEAS):
            return Jugada(True, terminada=True, ganador=self.jugador_actual)
        if all(c is not None for c in self.casillas):
            return Jugada(True, terminada=True)
        return Jugada(True)

    def tablero(self) -> str:
        def celda(i):
            return self._VACIAS[i] if self.casillas[i] is None else FICHAS[self.casillas[i]]
        return "\n".join("[C]" + "  ".join(celda(f * 3 + c) for c in range(3)) for f in range(3))


class Conecta4(Partida):
    clave = "conecta4"
    nombre = "Conecta 4"
    como_mover = "escribe el número de la columna (1 a 7)"
    COLUMNAS, FILAS = 7, 6
    _FICHAS = ("●", "◆")
    _VACIA = "○"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        #columnas[c] es la lista de fichas de abajo arriba
        self.columnas: list[list[int]] = [[] for _ in range(self.COLUMNAS)]

    def leer(self, texto: str):
        texto = texto.strip()
        return int(texto) - 1 if texto.isdigit() and 1 <= int(texto) <= self.COLUMNAS else None

    def _ficha(self, c: int, f: int) -> int | None:
        if 0 <= c < self.COLUMNAS and 0 <= f < len(self.columnas[c]):
            return self.columnas[c][f]
        return None

    def _gana(self, c: int, f: int) -> bool:
        quien = self._ficha(c, f)
        for dc, df in ((1, 0), (0, 1), (1, 1), (1, -1)):
            seguidas = 1
            for signo in (1, -1):
                paso = 1
                while self._ficha(c + dc * paso * signo, f + df * paso * signo) == quien:
                    seguidas += 1
                    paso += 1
            if seguidas >= 4:
                return True
        return False

    def aplicar(self, columna: int) -> Jugada:
        if len(self.columnas[columna]) >= self.FILAS:
            return Jugada(False, "Esa columna está llena.")
        self.columnas[columna].append(self.turno)
        if self._gana(columna, len(self.columnas[columna]) - 1):
            return Jugada(True, terminada=True, ganador=self.jugador_actual)
        if all(len(c) >= self.FILAS for c in self.columnas):
            return Jugada(True, terminada=True)
        return Jugada(True)

    def tablero(self) -> str:
        filas = []
        for f in range(self.FILAS - 1, -1, -1):
            fila = []
            for c in range(self.COLUMNAS):
                ficha = self._ficha(c, f)
                fila.append(self._VACIA if ficha is None else self._FICHAS[ficha])
            filas.append("[C]" + " ".join(fila))
        filas.append("[C]" + " ".join(str(c + 1) for c in range(self.COLUMNAS)))
        return "\n".join(filas)
