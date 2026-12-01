"""Pruebas: Gracias."""

import asyncio
import unittest

from bot import comandos, textos
from bot.funciones.comunidad import ranking
from tests.ayudantes import (
    contexto,
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestGracias(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        ranking.olvidar()

    def g(self, para, autor="uid-1", nick="Alex", comando="gracias"):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, bot_id="uid-bot",
                       menciones=[para] if para else [])
        return asyncio.run(comandos.responder(f"!{comando} @x", ctx))

    def test_dar_las_gracias(self):
        self.db.registrar_mensaje("123", "uid-2", "Steve")
        self.assertEqual(self.g("uid-2"), textos.GRACIAS_OK.format(
            de="Alex", para="Steve", total=1, puntos="punto"))
        self.assertEqual(self.g("uid-2", autor="uid-3", nick="Zombi"), textos.GRACIAS_OK.format(
            de="Zombi", para="Steve", total=2, puntos="puntos"))
        self.assertEqual(self.db.usuario("123", "uid-2").gracias, 2)

    def test_rep_es_lo_mismo(self):
        self.assertIn("1 punto", self.g("uid-2", comando="rep"))

    def test_no_vale_a_uno_mismo_ni_al_bot_ni_sin_mencion(self):
        self.assertEqual(self.g(None), textos.GRACIAS_FORMATO)
        self.assertEqual(self.g("uid-1"), textos.GRACIAS_A_TI_MISMO)
        self.assertEqual(self.g("uid-bot"), textos.GRACIAS_AL_BOT)
        self.assertIsNone(self.db.usuario("123", "uid-1"))

    def test_una_vez_al_dia_por_persona_y_tres_en_total(self):
        self.g("uid-2")
        self.assertEqual(self.g("uid-2"), textos.GRACIAS_REPETIDAS)
        self.g("uid-3")
        self.g("uid-4")
        self.assertEqual(self.g("uid-5"), textos.GRACIAS_LIMITE.format(maximo=3))
        self.assertEqual(self.db.usuario("123", "uid-2").gracias, 1)
        self.assertIsNone(self.db.usuario("123", "uid-5"))

    def test_quien_no_ha_escrito_aun_no_cuenta_mensajes(self):
        self.g("uid-2")
        usuario = self.db.usuario("123", "uid-2")
        self.assertEqual((usuario.mensajes, usuario.gracias), (0, 1))
        #y cuando escriba, conserva sus gracias
        self.db.registrar_mensaje("123", "uid-2", "Steve")
        self.assertEqual(self.db.usuario("123", "uid-2").gracias, 1)

    def test_top_gracias(self):
        self.db.registrar_mensaje("123", "uid-2", "Steve")
        self.db.registrar_mensaje("123", "uid-3", "Zombi")
        self.g("uid-2")
        self.g("uid-2", autor="uid-9")
        self.g("uid-3")
        texto = asyncio.run(comandos.responder("!top-gracias", contexto(db=self.db)))
        self.assertLess(texto.index("Steve"), texto.index("Zombi"))
        self.assertIn("2 gracias", texto)


if __name__ == "__main__":
    unittest.main()
