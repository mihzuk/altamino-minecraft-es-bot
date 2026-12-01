"""Pruebas: Domino."""

import unittest

from tests.ayudantes import tearDownModule  # noqa: F401


class TestDomino(unittest.TestCase):
    def partida(self, manos=None, mesa=None, pozo=None):
        import random as azar_mod

        from bot.funciones.mesa.partidas import Domino, Jugador
        p = Domino([Jugador("uid-1", "Alex"), Jugador("uid-2", "Steve")], azar=azar_mod.Random(1))
        if manos is not None:
            p.manos = manos
        if mesa is not None:
            p.mesa = mesa
        if pozo is not None:
            p.pozo = pozo
        return p

    def test_reparto(self):
        p = self.partida()
        self.assertEqual([len(m) for m in p.manos], [7, 7])
        self.assertEqual(len(p.pozo), 14)
        fichas = p.manos[0] + p.manos[1] + p.pozo
        self.assertEqual(len(set(fichas)), 28)
        self.assertIn("Tus fichas de dominó", p.privado(p.jugadores[0]))

    def test_poner_y_lados(self):
        p = self.partida(manos=[[(3, 5), (5, 6), (0, 0)], [(1, 1), (2, 3)]], mesa=[], pozo=[(4, 4)])
        self.assertTrue(p.jugar("uid-1", "3-5").valida)
        self.assertEqual(p.extremos, (3, 5))
        #Steve: su 2-3 encaja por la izquierda
        self.assertTrue(p.jugar("uid-2", "2-3").valida)
        self.assertEqual(p.mesa, [(2, 3), (3, 5)])
        self.assertEqual(p.jugar("uid-1", "0-0").error, "La ficha [0|0] no encaja en ningún extremo.")
        self.assertEqual(p.jugar("uid-1", "1-1").error, "No tienes la ficha [1|1].")
        self.assertTrue(p.jugar("uid-1", "6-5 derecha").valida)
        self.assertEqual(p.mesa[-1], (5, 6))

    def test_encaja_por_los_dos_lados(self):
        p = self.partida(manos=[[(3, 5)], [(1, 1)]], mesa=[(5, 2), (2, 3)], pozo=[])
        self.assertIn("di cuál", p.jugar("uid-1", "3-5").error)
        final = p.jugar("uid-1", "3-5 izquierda")
        self.assertEqual(p.mesa[0], (3, 5))
        self.assertTrue(final.terminada)
        self.assertEqual(final.ganador.user_id, "uid-1")

    def test_robar_y_pasar(self):
        p = self.partida(manos=[[(0, 0)], [(6, 6)]], mesa=[(3, 4)], pozo=[(4, 5)])
        self.assertEqual(p.jugar("uid-1", "pasar").error, "Aún quedan fichas en el pozo: escribe robar.")
        #robar no pasa el turno
        self.assertTrue(p.jugar("uid-1", "robar").valida)
        self.assertEqual(p.jugador_actual.user_id, "uid-1")
        self.assertEqual(p.jugar("uid-1", "robar").error, "Tienes alguna ficha que encaja: no hace falta robar.")
        self.assertTrue(p.jugar("uid-1", "4-5").valida)

    def test_partida_cerrada(self):
        p = self.partida(manos=[[(0, 1)], [(6, 6)]], mesa=[(3, 4)], pozo=[])
        self.assertTrue(p.jugar("uid-1", "pasar").valida)
        final = p.jugar("uid-2", "pasar")
        self.assertTrue(final.terminada)
        #gana quien tiene menos puntos
        self.assertEqual(final.ganador.user_id, "uid-1")


if __name__ == "__main__":
    unittest.main()
