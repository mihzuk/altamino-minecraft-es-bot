"""Pruebas: Copias."""

import os
import tempfile
import unittest

from tests.ayudantes import (
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestCopias(unittest.TestCase):
    def test_una_copia_al_dia_y_solo_las_ultimas(self):
        import sqlite3

        from bot.nucleo import copias
        with tempfile.TemporaryDirectory() as carpeta:
            db = nueva_db()
            db.registrar_mensaje("123", "uid-1", "Alex")
            ruta = copias.copia_de_hoy(db, carpeta, "2026-11-01", guardar=3)
            self.assertTrue(ruta.endswith("bot-2026-11-01.db"))
            #la copia es una base de datos completa
            con = sqlite3.connect(ruta)
            self.assertEqual(con.execute("SELECT nickname FROM usuarios").fetchone()[0], "Alex")
            con.close()
            #el mismo día no se repite
            self.assertIsNone(copias.copia_de_hoy(db, carpeta, "2026-11-01", guardar=3))
            for dia in ("2026-11-02", "2026-11-03", "2026-11-04"):
                copias.copia_de_hoy(db, carpeta, dia, guardar=3)
            self.assertEqual(sorted(os.listdir(carpeta)),
                             ["bot-2026-11-02.db", "bot-2026-11-03.db", "bot-2026-11-04.db"])

    def test_la_carpeta_va_junto_a_la_base_de_datos(self):
        from bot.nucleo import copias
        self.assertEqual(copias.carpeta_de_copias(os.path.join("datos", "bot.nucleo.db")),
                         os.path.join(os.path.abspath("datos"), "copias"))


if __name__ == "__main__":
    unittest.main()
