"""Pruebas de !seguir y !dejar-de-seguir, sin AltAmino de verdad."""

import asyncio
import unittest

from bot import comandos, textos
from bot.funciones.cuenta import seguir
from bot.nucleo.ajustes import AJUSTES
from tests.ayudantes import contexto, nueva_db, tearDownModule  # noqa: F401


class AltAminoFalso:
    def __init__(self, codigo=0, falla=False):
        self.codigo = codigo
        self.falla = falla
        self.hecho = []

    async def follow(self, user_id):
        return self._responder("seguir", user_id)

    async def unfollow(self, user_id):
        return self._responder("dejar", user_id)

    def _responder(self, accion, user_id):
        if self.falla:
            raise ConnectionError("sin conexión")
        self.hecho.append((accion, user_id))
        return {"api:statuscode": self.codigo}


class TestSeguir(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()

    def c(self, texto, altamino, **datos):
        ctx = contexto(db=self.db, sub_client=altamino, bot_id="uid-bigotes", **datos)
        return asyncio.run(comandos.responder(texto, ctx))

    def test_seguir_y_dejar_de_seguir(self):
        altamino = AltAminoFalso()
        self.assertEqual(self.c("!seguir", altamino), textos.SEGUIR_OK.format(nombre="Steve"))
        self.assertEqual(self.c("!dejar-de-seguir", altamino), textos.DEJAR_DE_SEGUIR_OK.format(nombre="Steve"))
        self.assertEqual(altamino.hecho, [("seguir", "uid-steve"), ("dejar", "uid-steve")])
        #queda apuntado: seguir a todos (si se enciende) no vuelve a seguirle
        self.assertEqual(seguir.a_quien_seguir(self.db, "123", [{"uid": "uid-steve"}], "uid-bigotes"), [])

    def test_si_altamino_no_deja(self):
        self.assertEqual(self.c("!seguir", AltAminoFalso(codigo=110)), textos.SEGUIR_FALLO)
        self.assertEqual(self.c("!seguir", AltAminoFalso(falla=True)), textos.SEGUIR_FALLO)
        self.assertEqual(self.c("!dejar-de-seguir", AltAminoFalso(falla=True)), textos.SEGUIR_FALLO)
        self.assertEqual(self.c("!seguir", AltAminoFalso(), autor_id="uid-bigotes"), textos.SEGUIR_FALLO)

    def test_seguir_a_todos_viene_apagado(self):
        self.assertEqual(AJUSTES["seguir"].por_defecto, "no")
        self.assertIn("!seguir", AJUSTES["seguir"].descripcion)
