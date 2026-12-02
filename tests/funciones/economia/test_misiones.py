"""Pruebas: Misiones."""

import unittest
import unittest.mock as mock

from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class TestMisiones(unittest.TestCase):
    def test_siempre_las_mismas_el_mismo_dia(self):
        from bot.funciones.economia.reglas_economia import MISIONES_AL_DIA, misiones_del_dia
        hoy = misiones_del_dia("uid-1", "2026-11-29")
        self.assertEqual(hoy, misiones_del_dia("uid-1", "2026-11-29"))
        self.assertEqual(len(hoy), MISIONES_AL_DIA)

    def test_completar_una_mision_da_el_premio(self):
        db = nueva_db()
        mision = [("minar", "Mina {meta} veces", 2, 40)]
        with mock.patch("bot.funciones.economia.reglas_economia.misiones_del_dia", return_value=mision):
            def minar():
                db.poner_espera("123", "uid-1", "minar", 0)
                return responder("!minar", db=db, autor_id="uid-1")

            self.assertNotIn("Misión cumplida", minar())
            self.assertIn("Misión cumplida", minar())
            #ya cobrada: no se paga dos veces
            self.assertNotIn("Misión cumplida", minar())
            self.assertEqual(db.esmeraldas("123", "uid-1"), 40)
            self.assertIn("hecha", responder("!misiones", db=db, autor_id="uid-1"))


if __name__ == "__main__":
    unittest.main()
