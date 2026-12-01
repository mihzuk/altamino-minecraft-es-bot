"""Pruebas de buscar a alguien por su nick (!perfil Alex sin mencionar)."""

import asyncio
import unittest
from types import SimpleNamespace

from bot.funciones.comunidad import personas
from bot.nucleo.db import BaseDeDatos


class SubClientFalso:
    def __init__(self, perfiles=()):
        self.perfiles = list(perfiles)
        self.busquedas = []

    async def search_users(self, nickname, start=0, size=25):
        self.busquedas.append(nickname)
        return [SimpleNamespace(userId=uid, nickname=nick) for uid, nick in self.perfiles]


class TestPersonas(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)
        self.db.registrar_mensaje("123", "uid-alex", "Alex")
        self.db.registrar_mensaje("123", "uid-grande", "Alex el Grande")
        self.db.registrar_mensaje("123", "uid-jose", "José")

    def resolver(self, texto, sub=None):
        return asyncio.run(personas.resolver(self.db, sub, "123", texto))

    def test_conocidos(self):
        self.assertEqual(self.resolver("!perfil alex"), ("!perfil @Alex", "uid-alex"))
        #sin importar tildes, y con @ escrito a mano
        self.assertEqual(self.resolver("!perfil @jose"), ("!perfil @José", "uid-jose"))
        #el resto del mensaje se queda igual
        self.assertEqual(self.resolver("!dar Alex 50"), ("!dar @Alex 50", "uid-alex"))

    def test_nicks_con_espacios(self):
        self.assertEqual(self.resolver("!dar Alex el Grande 20"), ("!dar @Alex_el_Grande 20", "uid-grande"))

    def test_pregunta_a_altamino_si_no_lo_conoce(self):
        sub = SubClientFalso([("uid-x", "Steve"), ("uid-y", "Steven")])
        self.assertEqual(self.resolver("!perfil steve", sub), ("!perfil @Steve", "uid-x"))
        self.assertEqual(sub.busquedas, ["steve"])
        #solo si coincide entero
        self.assertIsNone(self.resolver("!perfil Stev", sub))

    def test_lo_que_no_es_un_nick(self):
        sub = SubClientFalso()
        self.assertIsNone(self.resolver("!perfil", sub))
        self.assertIsNone(self.resolver("!perfil texto", sub))
        self.assertEqual(sub.busquedas, [])
        self.assertIsNone(self.resolver("!perfil Nadie", sub))


if __name__ == "__main__":
    unittest.main()
