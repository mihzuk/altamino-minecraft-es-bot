"""Pruebas: Sorteos."""

import os
import tempfile
import unittest

from bot import comandos, textos
from bot.funciones.eventos.sorteos import leer_sorteo, resolver
from bot.nucleo.db import BaseDeDatos
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class TestSorteos(unittest.TestCase):
    def preparar(self):
        self.db = nueva_db()

    def r(self, texto, autor="uid-1", nick="Alex", staff=False):
        return responder(texto, autor_id=autor, autor_nick=nick, es_staff=staff, chat_id="c",
                         db=self.db)

    def test_leer_el_comando(self):
        pedido = leer_sorteo(["30m", "Un", "rango", "especial"])
        self.assertEqual((pedido.segundos, pedido.ganadores, pedido.premio), (1800, 1, "Un rango especial"))
        pedido = leer_sorteo(["2h", "3", "Tres", "rangos"])
        self.assertEqual((pedido.ganadores, pedido.premio), (3, "Tres rangos"))
        #un número solo es el premio, no los ganadores
        self.assertEqual(leer_sorteo(["1h", "100"]).premio, "100")
        for malo in [[], ["30m"], ["mucho", "premio"], ["1h", "0", "premio"], ["1h", "11", "premio"]]:
            self.assertIsNone(leer_sorteo(malo), malo)

    def test_solo_el_staff_abre_sorteos(self):
        self.preparar()
        self.assertEqual(self.r("!sorteo 30m Un rango"), textos.SOLO_STAFF)
        self.assertIn("Un rango", self.r("!sorteo 30m Un rango", staff=True))
        self.assertEqual(self.r("!sorteo 1h Otro", staff=True), textos.SORTEO_EN_MARCHA)

    def test_sin_nada_explica_o_muestra_el_estado(self):
        self.preparar()
        self.assertEqual(self.r("!sorteo"), textos.SORTEO_NINGUNO)
        self.assertEqual(self.r("!sorteo", staff=True), textos.SORTEO_FORMATO)
        self.r("!sorteo 30m Un rango", staff=True)
        self.r("!participar", autor="uid-2")
        estado = self.r("!sorteo")
        self.assertIn("ᴘᴀʀᴛɪᴄɪᴘᴀɴᴛᴇꜱ — 1", estado)
        self.assertIn("Un rango", estado)

    def test_participar_una_vez(self):
        self.preparar()
        self.assertEqual(self.r("!participar"), textos.SORTEO_NINGUNO)
        self.r("!sorteo 30m Un rango", staff=True)
        self.assertEqual(self.r("!participar", autor="uid-2"), textos.PARTICIPAR_OK.format(total=1))
        self.assertEqual(self.r("!participar", autor="uid-2"), textos.PARTICIPAR_YA.format(total=1))
        self.assertEqual(self.r("!participar", autor="uid-3"), textos.PARTICIPAR_OK.format(total=2))

    def test_sortear_menciona_a_los_ganadores(self):
        self.preparar()
        self.r("!sorteo 30m 2 Dos rangos", staff=True)
        for i in range(5):
            self.r("!participar", autor=f"uid-{i}", nick=f"Jugador{i}")
        respuesta = self.r("!sortear", staff=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertEqual(len(respuesta.menciones), 2)
        self.assertEqual(len(set(respuesta.menciones)), 2)
        for uid in respuesta.menciones:
            self.assertIn("@Jugador" + uid[-1], respuesta.texto)
        #ya no hay sorteo abierto
        self.assertEqual(self.r("!participar"), textos.SORTEO_NINGUNO)

    def test_sortear_es_solo_para_el_staff(self):
        self.preparar()
        self.r("!sorteo 30m Un rango", staff=True)
        self.assertEqual(self.r("!sortear"), textos.SOLO_STAFF)

    def test_sin_participantes(self):
        self.preparar()
        self.r("!sorteo 30m Un rango", staff=True)
        respuesta = self.r("!sortear", staff=True)
        self.assertEqual(respuesta.menciones, [])
        self.assertIn("Nadie se apuntó", respuesta.texto)

    def test_no_se_sortea_dos_veces(self):
        self.preparar()
        sorteo = self.db.crear_sorteo("123", "c", "Premio", "uid-1", 1, 0)
        self.db.participar(sorteo.id, "uid-2", "Alex")
        self.assertIsNotNone(resolver(self.db, sorteo))
        self.assertIsNone(resolver(self.db, sorteo))

    def test_los_sorteos_sobreviven_a_un_reinicio(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "bot.nucleo.db")
            db = BaseDeDatos(ruta)
            sorteo = db.crear_sorteo("123", "c", "Premio", "uid-1", 1, 999)
            db.participar(sorteo.id, "uid-2", "Alex")
            db.cerrar()
            db = BaseDeDatos(ruta)
            self.assertEqual(db.sorteo_abierto("123", "c").premio, "Premio")
            self.assertEqual(db.participantes(sorteo.id), [("uid-2", "Alex")])
            self.assertEqual([s.id for s in db.sorteos_vencidos(1000)], [sorteo.id])
            db.cerrar()


if __name__ == "__main__":
    unittest.main()
