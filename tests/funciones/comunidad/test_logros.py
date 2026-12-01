"""Pruebas: Logros."""

import asyncio
import unittest

from bot import comandos
from tests.ayudantes import (
    contexto,
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestLogros(unittest.TestCase):
    def test_catalogo_bien_escrito(self):
        from bot.funciones.comunidad import logros
        claves = [lg.clave for lg in logros.catalogo()]
        self.assertEqual(len(claves), len(set(claves)))
        for logro in logros.catalogo():
            self.assertIn(logro.tipo, logros._MEDIDAS, logro.clave)
            self.assertGreater(logro.meta, 0)

    def test_se_desbloquean_una_vez(self):
        from bot.funciones.comunidad import logros
        db = nueva_db()
        for _ in range(99):
            db.registrar_mensaje("123", "uid-1", "Alex")
        self.assertEqual(logros.revisar(db, "123", "uid-1"), [])
        db.registrar_mensaje("123", "uid-1", "Alex")
        self.assertEqual([lg.clave for lg in logros.revisar(db, "123", "uid-1")], ["charlatan"])
        self.assertEqual(logros.revisar(db, "123", "uid-1"), [])
        db.casar("123", "uid-1", "Alex", "uid-2", "Steve")
        self.assertEqual([lg.clave for lg in logros.revisar(db, "123", "uid-1")], ["enamorado"])
        texto = asyncio.run(comandos.responder("!logros", contexto(db=db, autor_id="uid-1", autor_nick="Alex")))
        self.assertIn("2 de", texto)
        self.assertIn("◆ Charlatán", texto)


if __name__ == "__main__":
    unittest.main()
