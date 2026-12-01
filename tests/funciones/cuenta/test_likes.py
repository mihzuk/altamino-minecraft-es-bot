"""Pruebas de los likes a los blogs nuevos."""

import unittest

from bot.funciones.cuenta import likes
from bot.nucleo.db import BaseDeDatos


def blog(blog_id, autor="uid-alex", voto=0):
    return {"blogId": blog_id, "author": {"uid": autor}, "votedValue": voto}


class TestLikes(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)

    def test_la_primera_vez_solo_apunta(self):
        self.assertEqual(likes.a_cuales_dar_like(self.db, "123", [blog("viejo")], "uid-bot"), [])
        #lo que ya había no recibe like después
        self.assertEqual(likes.a_cuales_dar_like(self.db, "123", [blog("viejo")], "uid-bot"), [])

    def test_like_a_los_nuevos_de_mas_antiguo_a_mas_nuevo(self):
        likes.a_cuales_dar_like(self.db, "123", [blog("viejo")], "uid-bot")
        #la lista viene de la más nueva a la más antigua
        recientes = [blog("c"), blog("propio", autor="uid-bot"), blog("ya", voto=4), blog("b"), blog("viejo")]
        self.assertEqual(likes.a_cuales_dar_like(self.db, "123", recientes, "uid-bot"), ["b", "c"])
        #y no se repite
        self.assertEqual(likes.a_cuales_dar_like(self.db, "123", recientes, "uid-bot"), [])

    def test_como_mucho_unos_pocos_por_vuelta(self):
        likes.a_cuales_dar_like(self.db, "123", [blog("viejo")], "uid-bot")
        muchos = [blog(f"b{i}") for i in range(10)]
        elegidos = likes.a_cuales_dar_like(self.db, "123", muchos, "uid-bot")
        self.assertEqual(len(elegidos), likes.MAX_POR_VUELTA)
        #los más nuevos (b0 es el más nuevo de la lista)
        self.assertEqual(elegidos[-1], "b0")

    def test_cada_comunidad_aparte(self):
        likes.a_cuales_dar_like(self.db, "123", [blog("viejo")], "uid-bot")
        self.assertEqual(likes.a_cuales_dar_like(self.db, "150", [blog("nuevo")], "uid-bot"), [])


if __name__ == "__main__":
    unittest.main()
