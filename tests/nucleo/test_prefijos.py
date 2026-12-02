"""Pruebas: el prefijo de los comandos de cada comunidad (!config prefijo)."""

import unittest

from bot.nucleo import prefijos
from bot.nucleo.ajustes import Ajustes
from tests.ayudantes import (
    nueva_db,
    tearDownModule,  # noqa: F401
)


class PruebasPrefijos(unittest.TestCase):
    def test_cuales_valen(self):
        for bueno, limpio in (("!", "!"), (".", "."), ("b!", "b!"), ("B!", "b!"), ("?", "?"), ("$", "$")):
            self.assertEqual(prefijos.valido(bueno), limpio)
        #nada que empiece mensajes normales: ¡Hola!, ¿qué?, *suspira*, - lista, @mención
        for malo in ("¡", "¿", "*", "-", "@", "#", "a", "ab", "!!", "bb!", " ", ""):
            self.assertIsNone(prefijos.valido(malo), malo)

    def test_lo_que_llega(self):
        self.assertEqual(prefijos.a_interno(".ayuda juegos", "."), "!ayuda juegos")
        self.assertEqual(prefijos.a_interno("B!trivia", "b!"), "!trivia")
        #con otro prefijo no es para Bigotes (es de otro bot)
        self.assertIsNone(prefijos.a_interno("!ayuda", "."))
        self.assertIsNone(prefijos.a_interno("hola", "!"))
        self.assertIsNone(prefijos.a_interno(None, "!"))
        #la exclamación ancha de algunos teclados vale como !
        self.assertEqual(prefijos.a_interno("！diario", "!"), "!diario")

    def test_lo_que_escribe_bigotes(self):
        texto = "¡Hola! Escribe !ayuda o !𝗱𝗶𝗮𝗿𝗶𝗼. Mira https://x.com/a!b y ¡Miau!"
        self.assertEqual(prefijos.a_la_comunidad(texto, "."),
                         "¡Hola! Escribe .ayuda o .𝗱𝗶𝗮𝗿𝗶𝗼. Mira https://x.com/a!b y ¡Miau!")
        self.assertEqual(prefijos.a_la_comunidad(texto, "!"), texto)

    def test_es_un_ajuste_de_cada_comunidad(self):
        ajustes = Ajustes(nueva_db())
        self.assertEqual(ajustes.de("150").valor("prefijo"), "!")
        self.assertEqual(ajustes.de("150").poner("prefijo", "."), ".")
        self.assertIsNone(ajustes.de("150").poner("prefijo", "¡"))
        self.assertEqual(ajustes.de("150").valor("prefijo"), ".")
        self.assertEqual(ajustes.de("302").valor("prefijo"), "!")
        self.assertEqual(prefijos.a_interno(".ayuda", ajustes.de("150").valor("prefijo")), "!ayuda")
        self.assertIsNone(prefijos.a_interno(".ayuda", ajustes.de("302").valor("prefijo")))


if __name__ == "__main__":
    unittest.main()
