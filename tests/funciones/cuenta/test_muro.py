"""Pruebas: Muro."""

import unittest

from tests.ayudantes import (
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestMuro(unittest.TestCase):
    def test_a_cuales_contestar(self):
        from bot.funciones.cuenta import muro
        def c(cid, uid="uid-1"):
            return {"commentId": cid, "author": {"uid": uid, "nickname": "Alex"}}

        db = nueva_db()
        #la primera vez solo se apuntan
        self.assertEqual(muro.a_cuales_contestar(db, "123", [c("a"), c("b")], "uid-bot"), [])
        #del más antiguo al más nuevo, sin los del propio bot ni los ya vistos
        nuevos = muro.a_cuales_contestar(db, "123", [c("e"), c("d", "uid-bot"), c("c"), c("b")], "uid-bot")
        self.assertEqual([x["commentId"] for x in nuevos], ["c", "e"])
        self.assertEqual(muro.a_cuales_contestar(db, "123", [c("e"), c("c")], "uid-bot"), [])
        #como mucho cinco por vuelta
        muchos = [c(f"x{i}") for i in range(9)]
        self.assertEqual(len(muro.a_cuales_contestar(db, "123", muchos, "uid-bot")), muro.MAX_POR_VUELTA)

    def test_las_frases_llevan_el_nombre(self):
        from bot import datos
        for frase in datos.cargar("muro")["respuestas"]:
            self.assertIn("{nombre}", frase)


if __name__ == "__main__":
    unittest.main()
