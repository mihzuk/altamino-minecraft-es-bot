"""Pruebas: Cumpleanos."""

import unittest

from bot import textos
from bot.nucleo import tiempo
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class TestCumpleanos(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()

    def r(self, texto, autor="uid-1", nick="Alex"):
        return responder(texto, autor_id=autor, autor_nick=nick, chat_id="c", db=self.db)

    def test_leer_fechas(self):
        from bot.funciones.comunidad.cumpleanos import leer_fecha
        self.assertEqual(leer_fecha("15/03"), (15, 3))
        self.assertEqual(leer_fecha("5-3"), (5, 3))
        self.assertEqual(leer_fecha("29/02"), (29, 2))
        self.assertEqual(leer_fecha("01.12.2001"), (1, 12))
        for mala in ["31/04", "30/02", "0/5", "15/13", "mañana", "15", "15/03/x"]:
            self.assertIsNone(leer_fecha(mala), mala)

    def test_el_29_de_febrero(self):
        from datetime import date

        from bot.funciones.comunidad.cumpleanos import es_hoy
        self.assertTrue(es_hoy(29, 2, date(2027, 2, 28)))
        self.assertFalse(es_hoy(29, 2, date(2028, 2, 28)))
        self.assertTrue(es_hoy(29, 2, date(2028, 2, 29)))

    def test_guardar_ver_y_borrar(self):
        self.assertEqual(self.r("!cumple"), textos.CUMPLE_FORMATO)
        self.assertEqual(self.r("!cumple 15/03"), textos.CUMPLE_OK.format(fecha="15 de marzo"))
        self.assertEqual(self.r("!cumple"), textos.CUMPLE_TUYO.format(fecha="15 de marzo"))
        self.assertEqual(self.db.cumple("123", "uid-1").chat_id, "c")
        #se puede cambiar
        self.r("!cumple 2/11")
        self.assertEqual(self.r("!cumple"), textos.CUMPLE_TUYO.format(fecha="2 de noviembre"))
        self.assertEqual(self.r("!cumple borrar"), textos.CUMPLE_BORRADO)
        self.assertEqual(self.r("!cumple borrar"), textos.CUMPLE_NO_HAY)
        self.assertEqual(self.r("!cumple 31/02"), textos.CUMPLE_FORMATO)

    def test_cambiar_la_fecha_no_da_otra_felicitacion(self):
        self.r("!cumple 15/03")
        self.assertTrue(self.db.marcar_felicitado("123", "uid-1", 2026))
        self.r("!cumple 16/03")
        self.assertEqual(self.db.cumples_sin_felicitar(2026), [])
        self.assertFalse(self.db.marcar_felicitado("123", "uid-1", 2026))
        self.assertEqual(len(self.db.cumples_sin_felicitar(2027)), 1)

    def test_cumples_de_la_semana(self):
        from datetime import timedelta
        self.assertEqual(self.r("!cumples"), textos.CUMPLES_VACIO)
        hoy = tiempo.hoy()
        manana = hoy + timedelta(days=1)
        lejos = hoy + timedelta(days=20)
        self.r(f"!cumple {manana.day}/{manana.month}", autor="uid-2", nick="Steve")
        self.r(f"!cumple {hoy.day}/{hoy.month}")
        self.r(f"!cumple {lejos.day}/{lejos.month}", autor="uid-3", nick="Zombi")
        texto = self.r("!cumples")
        self.assertLess(texto.index("Alex — hoy"), texto.index("Steve — mañana"))
        self.assertNotIn("Zombi", texto)

    def test_cada_comunidad_tiene_los_suyos(self):
        self.r("!cumple 15/03")
        self.assertIsNone(self.db.cumple("999", "uid-1"))


if __name__ == "__main__":
    unittest.main()
