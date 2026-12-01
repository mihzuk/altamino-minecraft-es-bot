"""Pruebas: JuegosDeMesa."""

import unittest

from tests.ayudantes import tearDownModule  # noqa: F401


class TestJuegosDeMesa(unittest.TestCase):
    def jugadores(self):
        from bot.funciones.mesa.partidas import Jugador
        return [Jugador("uid-1", "Alex"), Jugador("uid-2", "Steve")]

    def test_tres_en_raya(self):
        from bot.funciones.mesa.partidas import TresEnRaya
        p = TresEnRaya(self.jugadores())
        #no es su turno: se ignora
        self.assertIsNone(p.jugar("uid-2", "5"))
        #algo que no es un movimiento: se ignora
        self.assertIsNone(p.jugar("uid-1", "hola"))
        for uid, casilla in [("uid-1", "1"), ("uid-2", "4"), ("uid-1", "2"), ("uid-2", "5")]:
            self.assertTrue(p.jugar(uid, casilla).valida)
        self.assertEqual(p.jugar("uid-1", "4").error, "Esa casilla ya está ocupada.")
        final = p.jugar("uid-1", "3")
        self.assertTrue(final.terminada)
        self.assertEqual(final.ganador.user_id, "uid-1")

    def test_tres_en_raya_empate(self):
        from bot.funciones.mesa.partidas import TresEnRaya
        p = TresEnRaya(self.jugadores())
        jugadas = ["1", "2", "3", "5", "4", "6", "8", "7", "9"]
        for i, casilla in enumerate(jugadas):
            resultado = p.jugar("uid-1" if i % 2 == 0 else "uid-2", casilla)
        self.assertTrue(resultado.terminada)
        self.assertIsNone(resultado.ganador)

    def test_conecta4(self):
        from bot.funciones.mesa.partidas import Conecta4
        p = Conecta4(self.jugadores())
        #Alex en la columna 1, Steve en la 2: Alex hace 4 en vertical
        for _ in range(3):
            p.jugar("uid-1", "1")
            p.jugar("uid-2", "2")
        final = p.jugar("uid-1", "1")
        self.assertEqual(final.ganador.user_id, "uid-1")
        #una diagonal
        p = Conecta4(self.jugadores())
        for col_1, col_2 in [("1", "2"), ("2", "3"), ("3", "4"), ("3", "4"), ("4", "7")]:
            p.jugar("uid-1", col_1)
            p.jugar("uid-2", col_2)
        final = p.jugar("uid-1", "4")
        self.assertEqual(final.ganador.user_id, "uid-1")

    def test_conecta4_columna_llena(self):
        from bot.funciones.mesa.partidas import Conecta4
        p = Conecta4(self.jugadores())
        for i in range(6):
            p.jugar("uid-1" if i % 2 == 0 else "uid-2", "1")
        self.assertEqual(p.jugar("uid-1", "1").error, "Esa columna está llena.")
        self.assertIn("1 2 3 4 5 6 7", p.tablero())

    def test_caducada(self):
        from bot.funciones.mesa.partidas import GestorPartidas, TresEnRaya
        ahora = [1000.0]
        gestor = GestorPartidas()
        partida = TresEnRaya(self.jugadores(), reloj=lambda: ahora[0])
        gestor.empezar("c", partida)
        self.assertEqual(gestor.caducadas(), [])
        ahora[0] += 301
        self.assertEqual(gestor.caducadas(), [("c", partida)])
        self.assertIsNone(gestor.partida("c"))

    def test_jugando_por_privado(self):
        from bot.funciones.mesa.partidas import Domino, GestorPartidas, TresEnRaya
        gestor = GestorPartidas()
        gestor.empezar("c1", TresEnRaya(self.jugadores()))
        self.assertEqual(gestor.jugando_por_privado(), set())
        #el dominó manda las fichas por privado
        gestor.empezar("c2", Domino(self.jugadores()))
        self.assertEqual(gestor.jugando_por_privado(), {"uid-1", "uid-2"})


if __name__ == "__main__":
    unittest.main()
