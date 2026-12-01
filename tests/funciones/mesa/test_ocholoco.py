"""Pruebas: OchoLoco."""

import unittest

from tests.ayudantes import tearDownModule  # noqa: F401


class TestOchoLoco(unittest.TestCase):
    def partida(self, manos, mesa, palo=None, mazo=None):
        import random as azar_mod

        from bot.funciones.mesa.partidas import Jugador, OchoLoco
        p = OchoLoco([Jugador("uid-1", "Alex"), Jugador("uid-2", "Steve")], azar=azar_mod.Random(2))
        p.manos, p.mesa, p.palo = manos, mesa, palo or mesa[1]
        if mazo is not None:
            p.mazo = mazo
        return p

    def test_leer_cartas(self):
        from bot.funciones.mesa.partidas.ocholoco import leer_carta
        self.assertEqual(leer_carta("7c"), (("7", "c"), None))
        self.assertEqual(leer_carta("10 picas"), (("10", "p"), None))
        self.assertEqual(leer_carta("J♥"), (("J", "c"), None))
        self.assertEqual(leer_carta("8p c"), (("8", "p"), "c"))
        for malo in ("hola", "7x", "11c", "8p xx"):
            self.assertIsNone(leer_carta(malo), malo)

    def test_reparto_sin_ocho_en_la_mesa(self):
        import random as azar_mod

        from bot.funciones.mesa.partidas import Jugador, OchoLoco
        for semilla in range(30):
            p = OchoLoco([Jugador("a", "A"), Jugador("b", "B")], azar=azar_mod.Random(semilla))
            self.assertNotEqual(p.mesa[0], "8")
            self.assertEqual([len(m) for m in p.manos], [7, 7])
            self.assertEqual(len(p.mazo) + 14 + 1, 52)

    def test_jugar(self):
        p = self.partida([[("7", "c"), ("2", "p"), ("8", "t")], [("7", "p"), ("K", "d")]], ("4", "c"))
        self.assertIn("no vale", p.jugar("uid-1", "2p").error)
        self.assertTrue(p.jugar("uid-1", "7c").valida)
        #mismo número
        self.assertTrue(p.jugar("uid-2", "7p").valida)
        #el 8 pide palo
        self.assertIn("elige palo", p.jugar("uid-1", "8t").error)
        self.assertTrue(p.jugar("uid-1", "8t d").valida)
        self.assertEqual(p.palo, "d")
        final = p.jugar("uid-2", "kd")
        self.assertTrue(final.terminada)
        self.assertEqual(final.ganador.user_id, "uid-2")

    def test_robar_y_pasar(self):
        p = self.partida([[("2", "p"), ("3", "p")], [("9", "t")]], ("5", "c"), mazo=[("5", "t")])
        self.assertEqual(p.jugar("uid-1", "pasar").error, "Aún quedan cartas: escribe robar.")
        self.assertTrue(p.jugar("uid-1", "robar").valida)
        self.assertEqual(p.jugador_actual.user_id, "uid-1")
        self.assertTrue(p.jugar("uid-1", "5t").valida)
        self.assertIn("Tus cartas del ocho loco", p.privado(p.jugadores[0]))


if __name__ == "__main__":
    unittest.main()
