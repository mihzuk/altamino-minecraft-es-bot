"""Pruebas: Perfil."""

import unittest
from types import SimpleNamespace

from bot import textos
from bot.nucleo import tiempo
from tests.ayudantes import (
    nueva_db,
    tearDownModule,  # noqa: F401
    top,
)


class TestPerfil(unittest.TestCase):
    def test_perfil_propio(self):
        db = nueva_db(reloj=lambda: 1_700_000_000)
        db.registrar_mensaje("123", "uid-steve", "Steve")
        db.registrar_mensaje("123", "uid-steve", "Steve")
        respuesta = top("!perfil", db=db)
        self.assertIn("Steve", respuesta)
        self.assertIn("ᴍᴇɴꜱᴀᴊᴇꜱ — 2", respuesta)
        self.assertIn(tiempo.fecha(1_700_000_000), respuesta)

    def test_perfil_de_otro_por_mencion(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-alex", "Alex")
        respuesta = top("!perfil @Alex", db=db, menciones=["uid-alex"])
        self.assertIn("Alex", respuesta)

    def test_perfil_del_propio_bot(self):
        respuesta = top("!perfil @Bigotes", menciones=["uid-bot"], bot_id="uid-bot")
        self.assertEqual(respuesta, textos.PERFIL_YO)

    def test_perfil_con_datos_nativos(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-steve", "Steve")
        nativo = SimpleNamespace(level=7, reputation=1234567, nickname="Steve")
        respuesta = top("!perfil", db=db, perfil_nativo=nativo)
        self.assertIn("ɴɪᴠᴇʟ — 7", respuesta)
        self.assertIn("ʀᴇᴘᴜᴛᴀᴄɪᴏɴ — 1.234.567", respuesta)
        self.assertIn("ᴍᴇɴꜱᴀᴊᴇꜱ — 1", respuesta)

    def test_perfil_solo_con_datos_nativos(self):
        #alguien que Bigotes no ha visto escribir, pero AltAmino sí conoce
        nativo = SimpleNamespace(level=2, reputation=10, nickname="Nuevo")
        respuesta = top("!perfil", perfil_nativo=nativo)
        self.assertIn("Nuevo", respuesta)
        self.assertNotIn("ᴍᴇɴꜱᴀᴊᴇꜱ", respuesta)

    def test_perfil_desconocido(self):
        self.assertEqual(top("!perfil"), textos.PERFIL_DESCONOCIDO)


if __name__ == "__main__":
    unittest.main()
