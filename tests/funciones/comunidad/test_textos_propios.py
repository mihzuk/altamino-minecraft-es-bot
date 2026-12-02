"""Pruebas: los textos de bienvenida y despedida que escribe el staff (!bienvenida y !despedida)."""

import asyncio
import unittest

from bot import textos
from bot.funciones.comunidad import bienvenidas, equipo
from bot.nucleo.ajustes import Ajustes
from tests.ayudantes import (
    SubClientRanking,
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class PruebasTextosPropios(unittest.TestCase):
    def setUp(self):
        equipo.olvidar()
        self.db = nueva_db()
        self.ajustes = Ajustes(self.db).de("123")
        self.sub = SubClientRanking()

    def c(self, texto, staff=True):
        respuesta = responder(texto, db=self.db, es_staff=staff, ajustes=self.ajustes, sub_client=self.sub,
                              autor_nick="Steve")
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def test_solo_el_staff(self):
        self.assertEqual(self.c("!bienvenida", staff=False), textos.SOLO_STAFF)
        self.assertEqual(self.c("!despedida texto adiós", staff=False), textos.SOLO_STAFF)

    def test_como_esta_y_como_se_cambia(self):
        texto = self.c("!bienvenida")
        self.assertIn("chat: el de siempre", texto)
        self.assertIn("muro: el de siempre", texto)
        for variable in bienvenidas.VARIABLES:
            self.assertIn(variable, texto)
        self.assertLessEqual(len(texto.splitlines()), 29)

    def test_cambiar_probar_y_restaurar(self):
        respuesta = self.c("!bienvenida chat ¡Hola, {usuario}!\nLee esto:\n{normas}")
        self.assertIn("el vuestro", respuesta)
        #se guarda tal cual, con sus saltos de línea
        self.assertEqual(bienvenidas.personalizado(self.db, "123", "chat"), "¡Hola, {usuario}!\nLee esto:\n{normas}")
        self.assertIn("chat: el vuestro", self.c("!bienvenida"))
        prueba = self.c("!bienvenida probar")
        self.assertIn("¡Hola, Steve!", prueba)
        self.assertIn("1. ", prueba)
        self.assertNotIn("{normas}", prueba)
        #el muro sigue con el de siempre
        self.assertIsNone(bienvenidas.personalizado(self.db, "123", "muro"))
        self.assertIn("Restaur", self.c("!bienvenida restaurar chat").replace("Hecho", "Restaur"))
        self.assertIsNone(bienvenidas.personalizado(self.db, "123", "chat"))

    def test_el_muro_aparte(self):
        self.c("!bienvenida muro ¡Bienvenido a la comunidad, {usuario}!")
        self.assertEqual(bienvenidas.personalizado(self.db, "123", "muro"), "¡Bienvenido a la comunidad, {usuario}!")
        self.assertIn("¡Bienvenido a la comunidad, Steve!", self.c("!bienvenida probar muro"))
        self.c("!bienvenida restaurar")
        self.assertIsNone(bienvenidas.personalizado(self.db, "123", "muro"))

    def test_textos_que_no_valen(self):
        self.assertIn("{nick}", self.c("!bienvenida chat Hola {nick}"))
        self.assertIn("Falta el texto", self.c("!bienvenida chat"))
        self.assertIn("demasiado largo", self.c("!bienvenida chat " + "a" * (bienvenidas.MAX_LARGO + 1)))
        demasiadas = "\n".join(["a"] * (bienvenidas.MAX_LINEAS + 1))
        self.assertIn("demasiadas líneas", self.c("!bienvenida chat " + demasiadas))
        #en la despedida no hay normas ni staff (ya se ha ido)
        self.assertIn("{normas}", self.c("!despedida texto Adiós {usuario}, {normas}"))
        self.assertIsNone(bienvenidas.personalizado(self.db, "123", "despedida"))
        #unas llaves que no son una variable no rompen nada
        self.assertIn("el vuestro", self.c("!despedida texto Adiós {usuario} :{"))

    def test_despedida(self):
        self.assertIn("en el chat: el de siempre", self.c("!despedida"))
        self.c("!despedida texto ¡Vuelve pronto, {usuario}!")
        self.assertEqual(bienvenidas.despedida(self.db, "123", "Alex"), "¡Vuelve pronto, Alex!")
        self.assertIn("¡Vuelve pronto, Steve!", self.c("!despedida probar"))
        self.c("!despedida restaurar")
        self.assertEqual(bienvenidas.despedida(self.db, "123", "Alex"), textos.DESPEDIDA.format(nombre="Alex"))

    def test_cada_comunidad_la_suya(self):
        self.c("!despedida texto Adiós {usuario}")
        self.assertIsNone(bienvenidas.personalizado(self.db, "150", "despedida"))


if __name__ == "__main__":
    unittest.main()
