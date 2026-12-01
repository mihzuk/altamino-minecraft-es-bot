"""Pruebas: Matrimonio."""

import asyncio
import unittest

from bot import comandos, textos
from tests.ayudantes import (
    contexto,
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestMatrimonio(unittest.TestCase):
    def setUp(self):
        from bot.funciones.roleplay.matrimonio import GestorPropuestas
        self.ahora = [1000.0]
        self.propuestas = GestorPropuestas(reloj=lambda: self.ahora[0])
        self.db = nueva_db()
        for uid, nick in (("uid-1", "Alex"), ("uid-2", "Steve"), ("uid-3", "Zombi")):
            self.db.registrar_mensaje("123", uid, nick)

    def m(self, texto, autor="uid-1", nick="Alex", menciones=()):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, bot_id="uid-bot",
                       menciones=list(menciones), propuestas=self.propuestas)
        respuesta = comandos.responder(texto, ctx)
        if asyncio.iscoroutine(respuesta):
            respuesta = asyncio.run(respuesta)
        return respuesta

    def test_proponer_y_aceptar(self):
        propuesta = self.m("!casarse @Steve", menciones=["uid-2"])
        self.assertEqual(propuesta.menciones, ["uid-2"])
        self.assertIn("@Steve", propuesta.texto)
        boda = self.m("!aceptar", autor="uid-2", nick="Steve")
        self.assertEqual(boda.menciones, ["uid-1"])
        self.assertEqual(self.db.pareja("123", "uid-1").pareja_id, "uid-2")
        self.assertEqual(self.db.pareja("123", "uid-2").pareja_nick, "Alex")
        #ya no queda nada que aceptar
        self.assertEqual(self.m("!aceptar", autor="uid-2", nick="Steve"), textos.NADA_PENDIENTE)

    def test_rechazar_y_caducar(self):
        self.m("!casarse @Steve", menciones=["uid-2"])
        self.assertEqual(self.m("!rechazar", autor="uid-2", nick="Steve").menciones, ["uid-1"])
        self.assertIsNone(self.db.pareja("123", "uid-1"))
        self.m("!casarse @Steve", menciones=["uid-2"])
        self.ahora[0] += 301
        self.assertEqual(self.m("!aceptar", autor="uid-2", nick="Steve"), textos.NADA_PENDIENTE)

    def test_casos_que_no_valen(self):
        self.assertEqual(self.m("!casarse"), textos.CASARSE_FORMATO)
        self.assertEqual(self.m("!casarse @Alex", menciones=["uid-1"]), textos.CASARSE_MISMO)
        self.assertEqual(self.m("!casarse @Bigotes", menciones=["uid-bot"]), textos.CASARSE_BIGOTES)
        self.db.casar("123", "uid-2", "Steve", "uid-3", "Zombi")
        self.assertEqual(self.m("!casarse @Steve", menciones=["uid-2"]),
                         textos.CASARSE_OTRO_CASADO.format(nombre="Steve"))
        self.assertEqual(self.m("!casarse @Alex", autor="uid-2", nick="Steve", menciones=["uid-1"]),
                         textos.CASARSE_YA_CASADO)

    def test_si_se_casa_con_otro_antes_de_aceptar(self):
        self.m("!casarse @Steve", menciones=["uid-2"])
        self.db.casar("123", "uid-1", "Alex", "uid-3", "Zombi")
        self.assertEqual(self.m("!aceptar", autor="uid-2", nick="Steve"), textos.CASARSE_LLEGO_TARDE)
        self.assertEqual(self.db.pareja("123", "uid-2"), None)

    def test_una_propuesta_nueva_sustituye_a_la_anterior(self):
        self.m("!casarse @Steve", menciones=["uid-2"])
        self.m("!casarse @Zombi", menciones=["uid-3"])
        self.assertEqual(self.m("!aceptar", autor="uid-2", nick="Steve"), textos.NADA_PENDIENTE)
        self.assertIsInstance(self.m("!aceptar", autor="uid-3", nick="Zombi"), comandos.Respuesta)

    def test_divorcio(self):
        self.assertEqual(self.m("!divorcio"), textos.DIVORCIO_NO)
        self.db.casar("123", "uid-1", "Alex", "uid-2", "Steve")
        self.assertEqual(self.m("!divorcio", autor="uid-2", nick="Steve"),
                         textos.DIVORCIO_OK.format(pareja="Alex"))
        self.assertIsNone(self.db.pareja("123", "uid-1"))
        self.assertIsNone(self.db.pareja("123", "uid-2"))

    def test_sale_en_el_perfil(self):
        self.db.casar("123", "uid-1", "Alex", "uid-2", "Steve")
        texto = self.m("!perfil")
        self.assertIn("Steve desde el", texto)


if __name__ == "__main__":
    unittest.main()
