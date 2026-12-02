"""Pruebas de "adivina el mob"."""

import asyncio
import unittest
import unittest.mock as mock

from bot import comandos, textos
from bot.funciones.coleccion import coleccion
from bot.funciones.mesa.partidas import adivina
from bot.funciones.mesa.partidas.adivina import GestorAdivina
from bot.funciones.temporada import temporada
from bot.nucleo.db import BaseDeDatos


async def sin_fotos(enlaces):
    return [None] * len(enlaces)


class TestAdivina(unittest.TestCase):
    def setUp(self):
        self.ahora = [1000.0]
        self.gestor = GestorAdivina(reloj=lambda: self.ahora[0])
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)
        self.mobs = coleccion.de_tema()

    def c(self, texto, **datos):
        ctx = comandos.Contexto(args=[], autor_id="uid-steve", autor_nick="Steve", com_id="123", db=self.db,
                                chat_id="chat-1", adivinanzas=self.gestor, **datos)
        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos), \
                mock.patch("bot.funciones.coleccion.coleccion.tirar", lambda azar=None, **_: (self.mobs["golem_hierro"], False)):
            return asyncio.run(comandos.responder(texto, ctx))

    def test_cara_a_medias(self):
        rejilla, colores = adivina.icono_a_medias(self.mobs["creeper"].icono, 0.4, "x")
        ocultos = sum(fila.count("?") for fila in rejilla)
        self.assertEqual(ocultos, 64 - round(64 * 0.4))
        self.assertIn("?", colores)
        #siempre igual con la misma semilla
        self.assertEqual(adivina.icono_a_medias(self.mobs["creeper"].icono, 0.4, "x")[0], rejilla)

    def test_acertar(self):
        self.assertIn("Vive en la llanura", self.c("!adivina"))
        self.assertEqual(self.c("!adivina"), textos.ADIVINA_YA)
        self.assertIsNone(comandos.coleccion.jugar_adivina(self.db, self.gestor, "chat-1", "uid-a", "A", "creeper"))
        acierto = comandos.coleccion.jugar_adivina(self.db, self.gestor, "chat-1", "uid-a", "Alex", "golem de hierro")
        self.assertEqual(acierto, textos.ADIVINA_ACIERTO.format(nombre="Alex", mob="Gólem de hierro", premio=15))
        self.assertEqual(self.db.esmeraldas("123", "uid-a"), adivina.PREMIO)
        self.assertEqual(temporada.puntos(self.db, "123", "uid-a"), temporada.PUNTOS["adivina"])
        self.assertIsNone(self.gestor.activa("chat-1"))

    def test_con_tarjeta(self):
        respuesta = self.c("!adivina", tarjetas=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertIsNotNone(respuesta.imagen)

    def test_pistas_y_final(self):
        self.c("!adivina")
        self.assertEqual(self.gestor.revisar(), [])
        self.ahora[0] += adivina.CADA_PISTA
        (_, partida, fin), = self.gestor.revisar()
        self.assertFalse(fin)
        pista = comandos.coleccion.aviso_adivina(partida, fin)
        #el dato no dice el nombre
        self.assertNotIn("Gólem", pista)
        self.ahora[0] += adivina.CADA_PISTA
        (_, partida, fin), = self.gestor.revisar()
        self.assertIn("empieza por «G» y tiene 15 letras", comandos.coleccion.aviso_adivina(partida, fin))
        self.ahora[0] += adivina.CADA_PISTA
        (_, partida, fin), = self.gestor.revisar()
        self.assertTrue(fin)
        self.assertEqual(comandos.coleccion.aviso_adivina(partida, fin), textos.ADIVINA_FIN.format(mob="Gólem de hierro"))
        self.assertIsNone(self.gestor.activa("chat-1"))

    def test_el_dato_no_da_la_respuesta(self):
        champi = self.mobs["champinaca_marron"]
        self.assertNotIn("champiñaca", comandos.coleccion._tapar(champi.dato, champi).lower())


if __name__ == "__main__":
    unittest.main()
