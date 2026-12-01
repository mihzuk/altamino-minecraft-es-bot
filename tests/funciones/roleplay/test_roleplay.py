"""Pruebas: Roleplay."""

import asyncio
import unicodedata
import unittest

from bot import comandos, textos
from bot.dibujo import estilo
from tests.ayudantes import (
    contexto,
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestRoleplay(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        self.db.registrar_mensaje("123", "uid-1", "Alex")
        self.db.registrar_mensaje("123", "uid-2", "Steve")

    def rp(self, texto, menciones=(), autor="uid-1", nick="Alex"):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, bot_id="uid-bot",
                       menciones=list(menciones))
        return asyncio.run(comandos.responder(texto, ctx))

    def test_no_pisa_otros_comandos(self):
        from bot.funciones.roleplay import comandos as roleplay
        nombres = roleplay.acciones()
        self.assertEqual(len(nombres), len(set(nombres)))
        for nombre in nombres:
            self.assertIn(nombre, comandos.COMANDOS)
        #cada acción sale en la ayuda o en los detalles
        ayuda = unicodedata.normalize("NFKC", textos.AYUDA_SECCIONES["roleplay"] + textos.DETALLES_AYUDA["bailar"])
        for nombre in nombres:
            self.assertIn(textos.PREFIJO + nombre, ayuda, nombre)

    def test_con_mencion(self):
        for nombre in ("abrazar", "regalar", "flecha"):
            respuesta = self.rp(f"!{nombre} @Steve", ["uid-2"])
            self.assertIsInstance(respuesta, comandos.Respuesta)
            self.assertIn("Alex", respuesta.texto)
            #la mención va entre las marcas invisibles, como la escribe la app
            self.assertIn(estilo.mencion("Steve"), respuesta.texto)
            self.assertEqual(respuesta.menciones, ["uid-2"])

    def test_sin_mencion(self):
        self.assertEqual(self.rp("!abrazar"), textos.ROLEPLAY_FORMATO.format(comando="abrazar"))
        self.assertIn("Alex", self.rp("!bailar"))
        self.assertEqual(self.rp("!abrazar @Alex", ["uid-1"]), textos.ROLEPLAY_A_TI_MISMO)
        from bot.funciones.roleplay.comandos import A_BIGOTES
        respuesta = self.rp("!acariciar @Bigotes", ["uid-bot"])
        self.assertTrue(any(f.format(de="Alex") in respuesta for f in A_BIGOTES))

    def test_bloquear(self):
        self.assertEqual(self.rp("!bloquear @Alex", ["uid-1"], autor="uid-2", nick="Steve"),
                         textos.BLOQUEAR_OK.format(nombre="Alex"))
        self.assertEqual(self.rp("!golpear @Steve", ["uid-2"]), textos.ROLEPLAY_BLOQUEADO)
        #a otros sí les puede hacer roleplay
        self.assertIsInstance(self.rp("!golpear @Zombi", ["uid-3"]), comandos.Respuesta)
        self.assertEqual(self.rp("!desbloquear @Alex", ["uid-1"], autor="uid-2", nick="Steve"),
                         textos.DESBLOQUEAR_OK.format(nombre="Alex"))
        self.assertIsInstance(self.rp("!golpear @Steve", ["uid-2"]), comandos.Respuesta)
        self.assertEqual(self.rp("!desbloquear @Alex", ["uid-1"], autor="uid-2", nick="Steve"),
                         textos.DESBLOQUEAR_NO.format(nombre="Alex"))
        self.assertEqual(self.rp("!bloquear"), textos.BLOQUEAR_FORMATO)


if __name__ == "__main__":
    unittest.main()
