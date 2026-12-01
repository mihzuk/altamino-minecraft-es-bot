"""Ajedrez con todas sus reglas, escrito para Bigotes (sin librerías de fuera).

El tablero es una lista de 64 casillas: el índice es fila * 8 + columna, con la fila 0 la del
1 (blancas) y la columna 0 la a. Cada pieza es una letra: mayúscula blanca, minúscula negra
(K rey, Q dama, R torre, B alfil, N caballo, P peón).

Los movimientos se escriben con casilla de salida y de llegada: e2e4 (o e2 e4, o e2-e4). Para
coronar se añade la pieza: e7e8D (D dama, T torre, A alfil, C caballo).
"""

import re
from dataclasses import dataclass

from bot.dibujo import tableros
from bot.funciones.mesa.partidas.base import Jugada, Partida

BLANCAS, NEGRAS = 0, 1
INICIAL = "RNBQKBNR" + "P" * 8 + "." * 32 + "p" * 8 + "rnbqkbnr"
_CORONACION = {"d": "Q", "q": "Q", "t": "R", "r": "R", "a": "B", "b": "B", "c": "N", "n": "N"}
_MOVIMIENTO = re.compile(r"^([a-h][1-8])\s*[- ]?\s*([a-h][1-8])\s*=?([dtacqrbn])?$")
_CABALLO = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
_REY = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
_TORRE = [(1, 0), (-1, 0), (0, 1), (0, -1)]
_ALFIL = [(1, 1), (1, -1), (-1, 1), (-1, -1)]


def casilla(nombre: str) -> int:
    """"e2" -> 12."""
    return (int(nombre[1]) - 1) * 8 + "abcdefgh".index(nombre[0])


def nombre_casilla(indice: int) -> str:
    return "abcdefgh"[indice % 8] + str(indice // 8 + 1)


def color_de(pieza: str) -> int | None:
    if pieza == ".":
        return None
    return BLANCAS if pieza.isupper() else NEGRAS


@dataclass(frozen=True)
class Movimiento:
    desde: int
    hasta: int
    corona: str | None = None


class Posicion:
    """El estado completo de una partida de ajedrez."""

    def __init__(self):
        self.tablero = list(INICIAL)
        self.turno = BLANCAS
        #enroques que aún se pueden hacer: K y Q blancas (corto y largo), k y q negras
        self.enroques = set("KQkq")
        #la casilla donde se puede capturar al paso, o None
        self.al_paso: int | None = None
        #movimientos seguidos sin capturas ni peones (para la regla de los 50)
        self.sin_capturas = 0
        self.repeticiones: dict[tuple, int] = {}
        self._apuntar_posicion()

    def _clave(self) -> tuple:
        return "".join(self.tablero), self.turno, "".join(sorted(self.enroques)), self.al_paso

    def _apuntar_posicion(self) -> None:
        clave = self._clave()
        self.repeticiones[clave] = self.repeticiones.get(clave, 0) + 1

    #ataques y movimientos

    def atacada(self, indice: int, por: int) -> bool:
        """True si alguna pieza del color `por` ataca esa casilla."""
        fila, col = divmod(indice, 8)

        def pieza_en(f, c):
            return self.tablero[f * 8 + c] if 0 <= f < 8 and 0 <= c < 8 else None

        def es(pieza, tipos):
            return pieza is not None and pieza != "." and color_de(pieza) == por and pieza.upper() in tipos

        #peones: atacan en diagonal hacia delante
        avance = 1 if por == BLANCAS else -1
        for dc in (-1, 1):
            if es(pieza_en(fila - avance, col + dc), "P"):
                return True
        for df, dc in _CABALLO:
            if es(pieza_en(fila + df, col + dc), "N"):
                return True
        for df, dc in _REY:
            if es(pieza_en(fila + df, col + dc), "K"):
                return True
        for direcciones, tipos in ((_TORRE, "RQ"), (_ALFIL, "BQ")):
            for df, dc in direcciones:
                f, c = fila + df, col + dc
                while 0 <= f < 8 and 0 <= c < 8:
                    pieza = self.tablero[f * 8 + c]
                    if pieza != ".":
                        if es(pieza, tipos):
                            return True
                        break
                    f, c = f + df, c + dc
        return False

    def rey(self, color: int) -> int:
        return self.tablero.index("K" if color == BLANCAS else "k")

    def en_jaque(self, color: int) -> bool:
        return self.atacada(self.rey(color), 1 - color)

    def _pseudolegales(self) -> list[Movimiento]:
        """Los movimientos del que tiene el turno, sin mirar si deja su rey en jaque."""
        color = self.turno
        movs = []
        for i, pieza in enumerate(self.tablero):
            if color_de(pieza) != color:
                continue
            fila, col = divmod(i, 8)
            tipo = pieza.upper()
            if tipo == "P":
                movs.extend(self._peon(i, fila, col, color))
            elif tipo in "NK":
                for df, dc in (_CABALLO if tipo == "N" else _REY):
                    f, c = fila + df, col + dc
                    if 0 <= f < 8 and 0 <= c < 8 and color_de(self.tablero[f * 8 + c]) != color:
                        movs.append(Movimiento(i, f * 8 + c))
                if tipo == "K":
                    movs.extend(self._enroques(i, color))
            else:
                direcciones = {"R": _TORRE, "B": _ALFIL, "Q": _TORRE + _ALFIL}[tipo]
                for df, dc in direcciones:
                    f, c = fila + df, col + dc
                    while 0 <= f < 8 and 0 <= c < 8:
                        destino = self.tablero[f * 8 + c]
                        if color_de(destino) == color:
                            break
                        movs.append(Movimiento(i, f * 8 + c))
                        if destino != ".":
                            break
                        f, c = f + df, c + dc
        return movs

    def _peon(self, i: int, fila: int, col: int, color: int) -> list[Movimiento]:
        avance = 1 if color == BLANCAS else -1
        inicio, ultima = (1, 7) if color == BLANCAS else (6, 0)
        destinos = []
        uno = i + 8 * avance
        if 0 <= fila + avance < 8 and self.tablero[uno] == ".":
            destinos.append(uno)
            dos = i + 16 * avance
            if fila == inicio and self.tablero[dos] == ".":
                destinos.append(dos)
        for dc in (-1, 1):
            if 0 <= col + dc < 8 and 0 <= fila + avance < 8:
                objetivo = (fila + avance) * 8 + col + dc
                if color_de(self.tablero[objetivo]) == 1 - color or objetivo == self.al_paso:
                    destinos.append(objetivo)
        movs: list[Movimiento] = []
        for destino in destinos:
            if destino // 8 == ultima:
                movs.extend(Movimiento(i, destino, corona) for corona in "QRBN")
            else:
                movs.append(Movimiento(i, destino))
        return movs

    def _enroques(self, i: int, color: int) -> list[Movimiento]:
        movs: list[Movimiento] = []
        enemigo = 1 - color
        if self.en_jaque(color):
            return movs
        fila = 0 if color == BLANCAS else 7
        corto, largo = ("K", "Q") if color == BLANCAS else ("k", "q")
        base = fila * 8
        #corto: f y g vacías y no atacadas
        if corto in self.enroques and self.tablero[base + 5] == "." and self.tablero[base + 6] == ".":
            if not self.atacada(base + 5, enemigo) and not self.atacada(base + 6, enemigo):
                movs.append(Movimiento(i, base + 6))
        #largo: b, c y d vacías; c y d no atacadas
        if largo in self.enroques and all(self.tablero[base + c] == "." for c in (1, 2, 3)):
            if not self.atacada(base + 3, enemigo) and not self.atacada(base + 2, enemigo):
                movs.append(Movimiento(i, base + 2))
        return movs

    def legales(self) -> list[Movimiento]:
        color = self.turno
        legales = []
        for mov in self._pseudolegales():
            copia = self.copia()
            copia._mover(mov)
            if not copia.en_jaque(color):
                legales.append(mov)
        return legales

    def copia(self) -> "Posicion":
        nueva = Posicion.__new__(Posicion)
        nueva.tablero = self.tablero[:]
        nueva.turno = self.turno
        nueva.enroques = set(self.enroques)
        nueva.al_paso = self.al_paso
        nueva.sin_capturas = self.sin_capturas
        nueva.repeticiones = dict(self.repeticiones)
        return nueva

    def _mover(self, mov: Movimiento) -> None:
        """Hace el movimiento (sin comprobar que sea legal) y pasa el turno."""
        pieza = self.tablero[mov.desde]
        capturada = self.tablero[mov.hasta]
        tipo = pieza.upper()
        color = self.turno
        #captura al paso: el peón capturado está detrás de la casilla de llegada
        if tipo == "P" and mov.hasta == self.al_paso:
            self.tablero[mov.hasta - 8 if color == BLANCAS else mov.hasta + 8] = "."
            capturada = "p"
        self.tablero[mov.hasta] = pieza
        self.tablero[mov.desde] = "."
        if mov.corona:
            self.tablero[mov.hasta] = mov.corona if color == BLANCAS else mov.corona.lower()
        #enroque: también se mueve la torre
        if tipo == "K" and abs(mov.hasta - mov.desde) == 2:
            fila = mov.desde // 8 * 8
            if mov.hasta % 8 == 6:
                self.tablero[fila + 5], self.tablero[fila + 7] = self.tablero[fila + 7], "."
            else:
                self.tablero[fila + 3], self.tablero[fila] = self.tablero[fila], "."
        #derechos de enroque: se pierden al mover el rey o la torre, o si capturan la torre
        for indice, letra in ((4, "KQ"), (0, "Q"), (7, "K"), (60, "kq"), (56, "q"), (63, "k")):
            if mov.desde == indice or mov.hasta == indice:
                self.enroques -= set(letra)
        self.al_paso = (mov.desde + mov.hasta) // 2 if tipo == "P" and abs(mov.hasta - mov.desde) == 16 else None
        self.sin_capturas = 0 if tipo == "P" or capturada != "." else self.sin_capturas + 1
        self.turno = 1 - color

    def jugar(self, mov: Movimiento) -> None:
        self._mover(mov)
        self._apuntar_posicion()

    def material_insuficiente(self) -> bool:
        """Solo reyes, o rey contra rey y un alfil o un caballo: nadie puede dar mate."""
        piezas = sorted(p.upper() for p in self.tablero if p not in ".Kk")
        return piezas in ([], ["B"], ["N"])

    def triple_repeticion(self) -> bool:
        return self.repeticiones.get(self._clave(), 0) >= 3


def desde_fen(fen: str) -> Posicion:
    """Una posición escrita en notación FEN (la estándar del ajedrez). Sirve para las pruebas."""
    partes = fen.split()
    posicion = Posicion()
    tablero = ["."] * 64
    for fila_texto, fila in zip(partes[0].split("/"), range(7, -1, -1), strict=True):
        col = 0
        for letra in fila_texto:
            if letra.isdigit():
                col += int(letra)
            else:
                tablero[fila * 8 + col] = letra
                col += 1
    posicion.tablero = tablero
    posicion.turno = BLANCAS if partes[1] == "w" else NEGRAS
    posicion.enroques = set(partes[2]) - {"-"}
    posicion.al_paso = casilla(partes[3]) if partes[3] != "-" else None
    posicion.sin_capturas = int(partes[4]) if len(partes) > 4 else 0
    posicion.repeticiones = {}
    posicion._apuntar_posicion()
    return posicion


def perft(posicion: Posicion, profundidad: int) -> int:
    """Cuántas partidas distintas hay a esa profundidad. Es la prueba estándar de que las reglas
    están bien: se compara con números conocidos."""
    if profundidad == 0:
        return 1
    total = 0
    for mov in posicion.legales():
        copia = posicion.copia()
        copia._mover(mov)
        total += perft(copia, profundidad - 1)
    return total


def leer_movimiento(texto: str) -> Movimiento | None:
    m = _MOVIMIENTO.match(texto.strip().lower())
    if not m:
        return None
    return Movimiento(casilla(m.group(1)), casilla(m.group(2)), _CORONACION.get(m.group(3)) if m.group(3) else None)


class Ajedrez(Partida):
    clave = "ajedrez"
    nombre = "Ajedrez"
    como_mover = "escribe de dónde a dónde, como e2e4 (para coronar: e7e8D)"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.posicion = Posicion()
        self.ultimo: Movimiento | None = None

    def leer(self, texto: str):
        return leer_movimiento(texto)

    def aplicar(self, mov: Movimiento) -> Jugada:
        legales = self.posicion.legales()
        #si llega a la última fila sin decir la pieza, corona dama
        if mov.corona is None and Movimiento(mov.desde, mov.hasta, "Q") in legales:
            mov = Movimiento(mov.desde, mov.hasta, "Q")
        if mov not in legales:
            pieza = self.posicion.tablero[mov.desde]
            if color_de(pieza) != self.posicion.turno:
                return Jugada(False, f"En {nombre_casilla(mov.desde)} no hay ninguna pieza tuya.")
            if self.posicion.en_jaque(self.posicion.turno):
                return Jugada(False, "Ese movimiento no vale: estás en jaque y tienes que salir de él.")
            return Jugada(False, "Ese movimiento no vale.")
        self.posicion.jugar(mov)
        self.ultimo = mov
        rival_puede = self.posicion.legales()
        if not rival_puede:
            if self.posicion.en_jaque(self.posicion.turno):
                return Jugada(True, terminada=True, ganador=self.jugador_actual)
            return Jugada(True, terminada=True)
        if (self.posicion.sin_capturas >= 100 or self.posicion.material_insuficiente()
                or self.posicion.triple_repeticion()):
            return Jugada(True, terminada=True)
        return Jugada(True)

    @property
    def en_jaque(self) -> bool:
        return self.posicion.en_jaque(self.posicion.turno)

    def aviso(self) -> str:
        return "¡Jaque!" if self.en_jaque else ""

    def imagen(self) -> bytes | None:
        resaltadas = {self.ultimo.desde, self.ultimo.hasta} if self.ultimo else set()
        return tableros.tablero(self.posicion.tablero, resaltadas)

    def tablero(self) -> str:
        """El tablero en texto (por si no se puede enviar la imagen): mayúsculas blancas."""
        letras = {"K": "R", "Q": "D", "R": "T", "B": "A", "N": "C", "P": "P"}
        filas = []
        for f in range(7, -1, -1):
            fila = []
            for c in range(8):
                pieza = self.posicion.tablero[f * 8 + c]
                if pieza == ".":
                    fila.append("·")
                else:
                    letra = letras[pieza.upper()]
                    fila.append(letra if pieza.isupper() else letra.lower())
            filas.append(f"[C]{f + 1} " + " ".join(fila))
        filas.append("[C]  a b c d e f g h")
        return "\n".join(filas)
