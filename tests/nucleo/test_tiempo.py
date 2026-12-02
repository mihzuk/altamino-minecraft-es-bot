"""Pruebas: Tiempo, ZonaHoraria."""

import os
import unittest
import unittest.mock as mock

from bot.nucleo import tiempo
from bot.nucleo.tiempo import escribir_duracion, leer_duracion
from tests.ayudantes import tearDownModule  # noqa: F401


class TestTiempo(unittest.TestCase):
    def test_leer_duracion(self):
        casos = {"30m": 1800, "2h": 7200, "1d": 86400, "1h30m": 5400, "90s": 90, "1H": 3600,
                 "7d": 604800, "8d": None, "30s": None, "abc": None, "30": None, "m": None,
                 "": None, None: None, "1h 30m": None}
        for texto, esperado in casos.items():
            self.assertEqual(leer_duracion(texto), esperado, texto)

    def test_escribir_duracion(self):
        self.assertEqual(escribir_duracion(5400), "1 h 30 min")
        self.assertEqual(escribir_duracion(90000), "1 d 1 h")
        self.assertEqual(escribir_duracion(30), "1 min")
        self.assertEqual(escribir_duracion(3600), "1 h")
        self.assertEqual(escribir_duracion(86400), "1 d")
        self.assertEqual(escribir_duracion(-5), "0 min")


class TestZonaHoraria(unittest.TestCase):
    def tearDown(self):
        tiempo.usar_zona("America/Bogota")

    def test_las_fechas_van_con_la_hora_de_la_comunidad(self):
        #el 1 de enero de 1970 a las 00:00 UTC en Bogotá aún era 31 de diciembre
        tiempo.usar_zona("America/Bogota")
        self.assertEqual(tiempo.fecha(0), "31/12/1969")
        self.assertEqual(tiempo.fecha(0, "%H:%M"), "19:00")
        tiempo.usar_zona("Europe/Madrid")
        self.assertEqual(tiempo.fecha(0), "01/01/1970")
        self.assertEqual(tiempo.ahora().tzinfo.key, "Europe/Madrid")

    def test_zona_por_defecto_y_zona_mala(self):
        from bot.nucleo.config import Config
        with mock.patch.dict(os.environ, {"BOT_ZONA_HORARIA": ""}), mock.patch("bot.nucleo.config.cargar_env"):
            self.assertEqual(Config.desde_entorno().zona_horaria, "America/Bogota")
        with mock.patch.dict(os.environ, {"BOT_ZONA_HORARIA": "Marte/Base"}),              mock.patch("bot.nucleo.config.cargar_env"), self.assertRaises(SystemExit):
            Config.desde_entorno()


if __name__ == "__main__":
    unittest.main()
