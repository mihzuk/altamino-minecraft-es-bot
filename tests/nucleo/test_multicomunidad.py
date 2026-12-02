"""Pruebas: Bigotes en varias comunidades a la vez (ajustes, normas y a qué comunidades atiende)."""

import unittest

from bot.funciones.comunidad import normas
from bot.nucleo.ajustes import CLAVE, Ajustes, pasar_a_comunidad
from bot.nucleo.config import Config
from tests.ayudantes import (
    nueva_db,
    tearDownModule,  # noqa: F401
)

MINECRAFT, SONIC = "302", "150"


def config(comunidad_id="", **otros):
    return Config(email="", password="", device_id=None, comunidad_id=comunidad_id, **otros)


class PruebasComunidades(unittest.TestCase):
    def test_una_varias_o_ninguna(self):
        self.assertEqual(config("302").comunidades, ("302",))
        self.assertEqual(config("302, 150").comunidades, ("302", "150"))
        self.assertEqual(config("").comunidades, ())

    def test_a_cuales_atiende(self):
        varias = config("302,150")
        self.assertTrue(varias.atiende(302))
        self.assertTrue(varias.atiende("150"))
        self.assertFalse(varias.atiende(999))
        #sin BOT_COMUNIDAD_ID, en todas
        self.assertTrue(config("").atiende(999))


class PruebasAjustesPorComunidad(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        self.ajustes = Ajustes(self.db, config(tarjetas=False))

    def test_cada_comunidad_los_suyos(self):
        self.ajustes.de(SONIC).poner("formato", "no")
        self.assertFalse(self.ajustes.de(SONIC).si("formato"))
        self.assertTrue(self.ajustes.de(MINECRAFT).si("formato"))
        self.assertTrue(self.ajustes.de(SONIC).cambiado("formato"))
        self.assertFalse(self.ajustes.de(MINECRAFT).cambiado("formato"))

    def test_si_no_lo_cambio_vale_el_general_y_luego_el_env(self):
        #el .env apaga las tarjetas
        self.assertFalse(self.ajustes.de(SONIC).si("tarjetas"))
        self.ajustes.poner("tarjetas", "si")
        self.assertTrue(self.ajustes.de(SONIC).si("tarjetas"))
        self.ajustes.de(SONIC).poner("tarjetas", "no")
        self.assertFalse(self.ajustes.de(SONIC).si("tarjetas"))
        #quitar en una comunidad vuelve al general
        self.ajustes.de(SONIC).quitar("tarjetas")
        self.assertTrue(self.ajustes.de(SONIC).si("tarjetas"))

    def test_los_de_la_cuenta_valen_en_todas(self):
        self.ajustes.de(SONIC).poner("espera", "7")
        self.assertEqual(self.ajustes.de(MINECRAFT).numero("espera"), 7)
        self.assertEqual(self.ajustes.numero("espera"), 7)

    def test_los_de_antes_pasan_a_la_principal(self):
        #así estaba guardado antes de haber varias comunidades
        self.ajustes.poner("automod", "si")
        self.ajustes.poner("normas", "https://altamino.top/normas")
        self.ajustes.poner("espera", "5")
        self.assertEqual(pasar_a_comunidad(self.db, MINECRAFT), 2)
        self.assertTrue(self.ajustes.de(MINECRAFT).si("automod"))
        self.assertEqual(self.ajustes.de(MINECRAFT).valor("normas"), "https://altamino.top/normas")
        #no se cuelan en Sonic, y la espera (de la cuenta) se queda como estaba
        self.assertFalse(self.ajustes.de(SONIC).si("automod"))
        self.assertEqual(self.ajustes.de(SONIC).valor("normas"), "")
        self.assertEqual(self.ajustes.de(SONIC).numero("espera"), 5)
        #la segunda vez ya no hay nada que pasar
        self.assertEqual(pasar_a_comunidad(self.db, MINECRAFT), 0)

    def test_no_pisa_lo_que_la_comunidad_ya_tiene(self):
        self.ajustes.de(MINECRAFT).poner("automod", "no")
        self.db.guardar_ajuste(CLAVE + "automod", "si")
        pasar_a_comunidad(self.db, MINECRAFT)
        self.assertFalse(self.ajustes.de(MINECRAFT).si("automod"))
        self.assertIsNone(self.db.ajuste(CLAVE + "automod"))


class PruebasNormasPorComunidad(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()

    def test_cada_comunidad_las_suyas(self):
        originales = normas.lista(self.db, SONIC)
        self.assertTrue(normas.anadir(self.db, MINECRAFT, "Nada de griefing"))
        self.assertIn("Nada de griefing", normas.lista(self.db, MINECRAFT))
        self.assertEqual(normas.lista(self.db, SONIC), originales)
        normas.restaurar(self.db, MINECRAFT)
        self.assertEqual(normas.lista(self.db, MINECRAFT), originales)

    def test_las_de_antes_pasan_a_la_principal(self):
        self.db.guardar_ajuste(normas.CLAVE, '["Sé amable"]')
        self.assertTrue(normas.pasar_a_comunidad(self.db, MINECRAFT))
        self.assertEqual(normas.lista(self.db, MINECRAFT), ["Sé amable"])
        self.assertNotEqual(normas.lista(self.db, SONIC), ["Sé amable"])
        self.assertFalse(normas.pasar_a_comunidad(self.db, MINECRAFT))


if __name__ == "__main__":
    unittest.main()
