"""Pruebas: Ajedrez."""

import unittest

from tests.ayudantes import tearDownModule  # noqa: F401


class TestAjedrez(unittest.TestCase):
    def test_perft(self):
        #la prueba estándar de que las reglas están bien: cuántas partidas posibles hay a cierta
        #profundidad, comparado con números conocidos (posiciones de chessprogramming.org)
        from bot.funciones.mesa.partidas.ajedrez import Posicion, desde_fen, perft
        self.assertEqual([perft(Posicion(), d) for d in (1, 2, 3)], [20, 400, 8902])
        casos = [
            ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", 2, 2039),
            ("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", 3, 2812),
            ("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", 2, 264),
            ("rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", 2, 1486),
        ]
        for fen, profundidad, esperado in casos:
            self.assertEqual(perft(desde_fen(fen), profundidad), esperado, fen)

    def partida(self):
        from bot.funciones.mesa.partidas import Ajedrez, Jugador
        return Ajedrez([Jugador("uid-1", "Alex"), Jugador("uid-2", "Steve")])

    def jugar(self, partida, movimientos):
        resultado = None
        for i, mov in enumerate(movimientos):
            resultado = partida.jugar("uid-1" if i % 2 == 0 else "uid-2", mov)
            self.assertTrue(resultado and resultado.valida, mov)
        return resultado

    def test_mate_pastor(self):
        p = self.partida()
        final = self.jugar(p, ["e2e4", "e7e5", "f1c4", "b8c6", "d1h5", "g8f6", "h5f7"])
        self.assertTrue(final.terminada)
        self.assertEqual(final.ganador.user_id, "uid-1")

    def test_movimientos_que_no_valen(self):
        p = self.partida()
        self.assertIsNone(p.jugar("uid-1", "hola"))
        self.assertIsNone(p.jugar("uid-2", "e7e5"))
        self.assertIn("no hay ninguna pieza tuya", p.jugar("uid-1", "e7e5").error)
        self.assertEqual(p.jugar("uid-1", "e2e5").error, "Ese movimiento no vale.")
        #se aceptan varias formas de escribirlo
        self.assertTrue(p.jugar("uid-1", "E2-E4").valida)

    def test_jaque(self):
        p = self.partida()
        self.jugar(p, ["e2e4", "f7f6", "d1h5"])
        self.assertEqual(p.aviso(), "¡Jaque!")
        self.assertIn("estás en jaque", p.jugar("uid-2", "a7a6").error)

    def test_enroque_al_paso_y_coronacion(self):
        from bot.funciones.mesa.partidas.ajedrez import casilla, desde_fen
        p = self.partida()
        #enroque corto blanco
        p.posicion = desde_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
        self.assertTrue(p.jugar("uid-1", "e1g1").valida)
        self.assertEqual(p.posicion.tablero[casilla("f1")], "R")
        #captura al paso
        p.posicion = desde_fen("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
        p.turno = 0
        self.assertTrue(p.jugar("uid-1", "e5d6").valida)
        self.assertEqual(p.posicion.tablero[casilla("d5")], ".")
        #coronación: sin decir la pieza, dama; con C, caballo
        p.posicion = desde_fen("8/P6k/8/8/8/8/8/4K3 w - - 0 1")
        p.turno = 0
        self.assertTrue(p.jugar("uid-1", "a7a8").valida)
        self.assertEqual(p.posicion.tablero[casilla("a8")], "Q")
        p.posicion = desde_fen("8/P6k/8/8/8/8/8/4K3 w - - 0 1")
        p.turno = 0
        p.jugar("uid-1", "a7a8C")
        self.assertEqual(p.posicion.tablero[casilla("a8")], "N")

    def test_ahogado_es_tablas(self):
        from bot.funciones.mesa.partidas.ajedrez import desde_fen
        p = self.partida()
        p.posicion = desde_fen("7k/8/6Q1/8/8/8/8/K7 w - - 0 1")
        final = p.jugar("uid-1", "g6f7")
        self.assertTrue(final.terminada)
        self.assertIsNone(final.ganador)

    def test_imagen_del_tablero(self):
        p = self.partida()
        self.jugar(p, ["e2e4"])
        self.assertTrue(p.imagen().startswith(b"\xff\xd8"))


if __name__ == "__main__":
    unittest.main()
