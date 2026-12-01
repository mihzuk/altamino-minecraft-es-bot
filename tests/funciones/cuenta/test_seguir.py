"""Pruebas de cómo Bigotes sigue a los miembros de la comunidad."""

import unittest

from bot.funciones.cuenta import seguir
from bot.nucleo.db import BaseDeDatos


class TestSeguir(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)

    def test_a_quien_seguir(self):
        perfiles = [{"uid": "uid-bot"}, {"uid": "uid-a"}, {"uid": "uid-a"}, {"uid": "uid-b", "followingStatus": 1},
                    {"uid": "uid-c"}, {"nickname": "sin id"}]
        #ni el propio Bigotes, ni repetidos, ni a quien ya sigue
        self.assertEqual(seguir.a_quien_seguir(self.db, "123", perfiles, "uid-bot"), ["uid-a", "uid-c"])
        #al que ya seguía en AltAmino queda apuntado
        self.assertEqual(seguir.cuantos(self.db, "123"), 1)

    def test_no_se_pide_dos_veces(self):
        seguir.apuntar(self.db, "123", ["uid-a"])
        seguir.apuntar(self.db, "123", ["uid-b"], bien=False)
        perfiles = [{"uid": "uid-a"}, {"uid": "uid-b"}, {"uid": "uid-c"}]
        self.assertEqual(seguir.a_quien_seguir(self.db, "123", perfiles, None), ["uid-c"])
        #en otra comunidad, todos
        self.assertEqual(seguir.a_quien_seguir(self.db, "150", perfiles, None), ["uid-a", "uid-b", "uid-c"])
        #los fallidos no cuentan como seguidos
        self.assertEqual(seguir.cuantos(self.db, "123"), 1)

    def test_recorrido_de_los_antiguos(self):
        self.assertEqual(seguir.cursor(self.db, "123"), 0)
        seguir.avanzar(self.db, "123", 20)
        seguir.avanzar(self.db, "123", 20)
        self.assertEqual(seguir.cursor(self.db, "123"), 40)
        #una página vacía: ya pasó por todos
        seguir.avanzar(self.db, "123", 0)
        self.assertIsNone(seguir.cursor(self.db, "123"))
        seguir.avanzar(self.db, "123", 20)
        self.assertIsNone(seguir.cursor(self.db, "123"))

    def test_fue_bien(self):
        self.assertTrue(seguir.fue_bien({"api:statuscode": 0}))
        self.assertTrue(seguir.fue_bien({}))
        self.assertFalse(seguir.fue_bien({"api:statuscode": 229}))

    def test_no_existe(self):
        self.assertTrue(seguir.no_existe(RuntimeError("Function does not exists. It will be implemented later.")))
        self.assertFalse(seguir.no_existe(RuntimeError("timeout")))


if __name__ == "__main__":
    unittest.main()
