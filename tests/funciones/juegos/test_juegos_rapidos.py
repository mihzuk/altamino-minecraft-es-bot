"""Pruebas: JuegosRapidos."""

import asyncio
import unittest
import unittest.mock as mock

from bot import comandos, textos
from tests.ayudantes import (
    contexto,
    tearDownModule,  # noqa: F401
)


class TestJuegosRapidos(unittest.TestCase):
    def j(self, texto, menciones=(), **datos):
        ctx = contexto(autor_id="uid-1", autor_nick="Alex", bot_id="uid-bot",
                       menciones=list(menciones), **datos)
        respuesta = comandos.responder(texto, ctx)
        if asyncio.iscoroutine(respuesta):
            respuesta = asyncio.run(respuesta)
        return respuesta

    def test_8ball(self):
        from bot import datos
        respuestas = datos.cargar("juegos")["respuestas_8ball"]
        self.assertEqual(self.j("!8ball"), textos.BOLA_FORMATO)
        texto = self.j("!8ball ¿lloverá?")
        self.assertIn("¿lloverá?", texto)
        self.assertTrue(any(r in texto for r in respuestas))

    def test_ruleta(self):
        from bot import datos
        premios = [p["premio"] for p in datos.cargar("juegos")["premios_ruleta"]]
        texto = self.j("!ruleta")
        self.assertIn("Alex", texto)
        self.assertTrue(any(p in texto for p in premios))

    def test_la_compatibilidad_no_cambia(self):
        from bot.funciones.juegos.azar import compatibilidad
        valores = {compatibilidad("a", "b") for _ in range(5)} | {compatibilidad("b", "a")}
        self.assertEqual(len(valores), 1)
        for i in range(50):
            self.assertTrue(0 <= compatibilidad(f"u{i}", "x") <= 100)

    def test_nombre_de_pareja(self):
        from bot.funciones.juegos.azar import nombre_pareja
        self.assertEqual(nombre_pareja("Alex", "Steve"), "Aleve")
        self.assertEqual(nombre_pareja("A", "B"), "AB")

    def test_ship_en_texto(self):
        from bot.funciones.juegos.azar import compatibilidad
        self.assertEqual(self.j("!ship"), textos.SHIP_FORMATO)
        self.assertEqual(self.j("!ship @a @a", ["uid-2", "uid-2"]), textos.SHIP_MISMO)
        texto = self.j("!ship @Steve", ["uid-2"])
        self.assertIn(f"{compatibilidad('uid-1', 'uid-2')}%", texto)
        self.assertIn("ᴀʟᴇx", texto)
        #con Bigotes siempre sale 100
        self.assertIn("100%", self.j("!ship @Bigotes", ["uid-bot"]))

    def test_ship_como_tarjeta(self):
        async def sin_fotos(enlaces):
            return [None] * len(enlaces)

        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos):
            respuesta = self.j("!ship @a @b", ["uid-2", "uid-3"], tarjetas=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertTrue(respuesta.imagen.startswith(b"\xff\xd8"))
        self.assertIn("%", respuesta.respaldo)


if __name__ == "__main__":
    unittest.main()
