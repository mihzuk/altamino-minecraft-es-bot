"""Pruebas: Servicios."""

import asyncio
import unittest
import unittest.mock as mock

from bot import comandos, textos
from tests.ayudantes import (
    contexto,
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class TestServicios(unittest.TestCase):
    def test_leer_direccion(self):
        from bot.funciones.juegos.externo import leer_direccion
        self.assertEqual(leer_direccion("MC.Ejemplo.com"), "mc.ejemplo.com")
        self.assertEqual(leer_direccion("https://mc.ejemplo.com/"), "mc.ejemplo.com")
        self.assertEqual(leer_direccion("mc.ejemplo.com:25566"), "mc.ejemplo.com:25566")
        self.assertEqual(leer_direccion("123.45.67.89"), "123.45.67.89")
        for mala in ["localhost", "mc.ejemplo.com:99999", "mc ejemplo.com", "a/b.com", "-a.com",
                     "x" * 120 + ".com", "mc.ejemplo.com:abc"]:
            self.assertIsNone(leer_direccion(mala), mala)

    def test_leer_estado(self):
        from bot.funciones.juegos.externo import leer_estado
        apagado = leer_estado("a.com", {"online": False})
        self.assertFalse(apagado.encendido)
        encendido = leer_estado("a.com", {"online": True, "players": {"online": 5, "max": 20},
                                          "version": "1.21", "motd": {"clean": [" Hola ", "", "mundo"]}})
        self.assertEqual((encendido.jugadores, encendido.maximo, encendido.motd), (5, 20, "Hola mundo"))

    def server(self, texto, estado=None, falla=False):
        from bot.funciones.juegos.externo import EstadoServidor

        async def falso(direccion):
            if falla:
                raise TimeoutError
            return estado or EstadoServidor(direccion, True, 1234, 5000, "1.21", "Bienvenidos")

        with mock.patch("bot.funciones.juegos.externo.estado_servidor", falso):
            return asyncio.run(comandos.responder(texto, contexto()))

    def test_server(self):
        from bot.funciones.juegos.externo import EstadoServidor
        self.assertEqual(self.server("!server"), textos.SERVER_FORMATO)
        self.assertEqual(self.server("!server nada"), textos.SERVER_FORMATO)
        texto = self.server("!server mc.ejemplo.com")
        self.assertIn("mc.ejemplo.com", texto)
        self.assertIn("1.234 de 5.000", texto)
        self.assertIn("Bienvenidos", texto)
        self.assertEqual(self.server("!server mc.ejemplo.com", EstadoServidor("mc.ejemplo.com", False)),
                         textos.SERVER_APAGADO.format(direccion="mc.ejemplo.com"))
        self.assertEqual(self.server("!server mc.ejemplo.com", falla=True), textos.SERVER_ERROR)

    def test_leer_articulo_wiki(self):
        from bot.funciones.juegos.externo import MAXIMO_RESUMEN, leer_articulo
        self.assertIsNone(leer_articulo({"batchcomplete": True}))
        articulo = leer_articulo({"query": {"pages": [{"title": "Portal del Nether", "extract": "Un  portal.\nSirve.",
                                                         "fullurl": "https://es.minecraft.wiki/w/Portal_del_Nether"}]}})
        self.assertEqual(articulo.resumen, "Un portal. Sirve.")
        self.assertEqual(articulo.enlace, "https://es.minecraft.wiki/w/Portal_del_Nether")
        largo = leer_articulo({"query": {"pages": [{"title": "Largo", "extract": "Frase muy larga. " * 60}]}})
        self.assertLessEqual(len(largo.resumen), MAXIMO_RESUMEN)
        self.assertTrue(largo.resumen.endswith("."))
        self.assertEqual(largo.enlace, "https://es.minecraft.wiki/w/Largo")

    def wiki(self, texto, articulo=None, falla=False):
        async def falso(termino):
            if falla:
                raise TimeoutError
            return articulo

        with mock.patch("bot.funciones.juegos.externo.buscar_wiki", falso):
            return asyncio.run(comandos.responder(texto, contexto()))

    def test_wiki(self):
        from bot.funciones.juegos.externo import ArticuloWiki
        self.assertEqual(self.wiki("!wiki"), textos.WIKI_FORMATO)
        self.assertEqual(self.wiki("!wiki zzz"), textos.WIKI_NADA.format(termino="zzz"))
        self.assertEqual(self.wiki("!wiki ajolote", falla=True), textos.WIKI_ERROR)
        texto = self.wiki("!wiki ajolote", ArticuloWiki("Ajolote", "Una criatura pasiva.",
                                                         "https://es.minecraft.wiki/w/Ajolote"))
        self.assertIn("Una criatura pasiva.", texto)
        self.assertIn("https://es.minecraft.wiki/w/Ajolote", texto)
        self.assertIn("CC BY-NC-SA", texto)

    def test_nether(self):
        from bot.funciones.juegos import coordenadas
        self.assertEqual(coordenadas.leer(["800,", "64,", "-240"]), (800.0, 64.0, -240.0))
        self.assertEqual(coordenadas.leer(["x:800", "z:-240"]), (800.0, None, -240.0))
        for malo in [[], ["hola"], ["1"], ["1", "2", "3", "4"], ["99999999", "0"]]:
            self.assertIsNone(coordenadas.leer(malo), malo)
        #se redondea hacia abajo, como en el juego
        self.assertEqual(coordenadas.al_nether(-1, 15), (-1, 1))
        self.assertEqual(coordenadas.a_superficie(100, -30), (800, -240))
        texto = responder("!nether 800 64 -240")
        self.assertIn("X 100 · Y 64 · Z -30", texto)
        self.assertIn("X 800 · Y 64 · Z -240", texto)
        self.assertIn("X 800 · Z -240", responder("!superficie 100 -30"))
        self.assertEqual(responder("!nether"), textos.NETHER_FORMATO)
        self.assertEqual(responder("!superficie a b"), textos.SUPERFICIE_FORMATO)

    def test_novedades_solo_staff(self):
        db = nueva_db()
        self.assertEqual(responder("!novedades aquí", db=db, chat_id="c"), textos.SOLO_STAFF)
        self.assertEqual(responder("!novedades aquí", db=db, chat_id="c", es_staff=True), textos.NOVEDADES_OK)
        self.assertEqual(db.ajuste("novedades_chat:123"), "c")
        self.assertEqual(responder("!novedades", db=db, chat_id="c", es_staff=True), textos.NOVEDADES_AQUI)
        self.assertEqual(responder("!novedades no", db=db, chat_id="c", es_staff=True),
                         textos.NOVEDADES_QUITADAS)
        self.assertIsNone(db.ajuste("novedades_chat:123"))


if __name__ == "__main__":
    unittest.main()
