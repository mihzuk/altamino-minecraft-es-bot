"""Pruebas: BienvenidaMuro."""

import unittest

from tests.ayudantes import (
    miembro,
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestBienvenidaMuro(unittest.TestCase):
    AHORA = 1_800_000_000

    def test_la_primera_vez_no_saluda_a_nadie(self):
        from bot.funciones.comunidad.bienvenidas import a_quien_saludar
        db = nueva_db()
        self.assertEqual(a_quien_saludar(db, "302", [miembro("a"), miembro("b")], "bot", self.AHORA), [])
        self.assertTrue(db.comunidad_vista("302"))

    def test_saluda_a_los_nuevos_en_orden_de_llegada(self):
        from bot.funciones.comunidad.bienvenidas import a_quien_saludar
        db = nueva_db()
        a_quien_saludar(db, "302", [miembro("viejo")], "bot", self.AHORA)
        #la lista viene del más nuevo al más antiguo
        lista = [miembro("c", 0.1), miembro("b", 0.5), miembro("viejo", 30)]
        self.assertEqual(a_quien_saludar(db, "302", lista, "bot", self.AHORA), [("b", "b"), ("c", "c")])
        #y no se repite
        self.assertEqual(a_quien_saludar(db, "302", lista, "bot", self.AHORA), [])

    def test_no_saluda_a_antiguos_ni_al_bot(self):
        from bot.funciones.comunidad.bienvenidas import a_quien_saludar
        db = nueva_db()
        a_quien_saludar(db, "302", [], "bot", self.AHORA)
        db.marcar_miembros_vistos("302", ["alguien"])
        lista = [miembro("bot", 0.1), miembro("antiguo", 24 * 5), miembro("nuevo", 1)]
        self.assertEqual(a_quien_saludar(db, "302", lista, "bot", self.AHORA), [("nuevo", "nuevo")])

    def test_como_mucho_diez_por_vuelta(self):
        from bot.funciones.comunidad.bienvenidas import MAX_POR_VUELTA, a_quien_saludar
        db = nueva_db()
        db.marcar_miembros_vistos("302", ["alguien"])
        lista = [miembro(f"m{i}", i * 0.01) for i in range(15)]
        self.assertEqual(len(a_quien_saludar(db, "302", lista, "bot", self.AHORA)), MAX_POR_VUELTA)

    def test_cada_comunidad_por_separado(self):
        db = nueva_db()
        db.marcar_miembros_vistos("302", ["a"])
        self.assertTrue(db.comunidad_vista("302"))
        self.assertFalse(db.comunidad_vista("150"))
        self.assertEqual(db.miembros_no_vistos("150", ["a"]), {"a"})


if __name__ == "__main__":
    unittest.main()


class TestYaSaludado(unittest.TestCase):
    def test_mira_si_hay_un_comentario_del_bot(self):
        from bot.funciones.comunidad.bienvenidas import ya_saludado
        self.assertTrue(ya_saludado([{"author": {"uid": "otro"}}, {"author": {"uid": "bot"}}], "bot"))
        self.assertFalse(ya_saludado([{"author": {"uid": "otro"}}, {"content": "sin autor"}], "bot"))
        self.assertFalse(ya_saludado([], "bot"))
        #sin saber quién es el bot no se puede decir que ya saludó
        self.assertFalse(ya_saludado([{"author": {"uid": None}}], None))
