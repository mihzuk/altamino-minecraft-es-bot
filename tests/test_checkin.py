"""Pruebas del check-in diario de Bigotes."""

import unittest
from datetime import date
from unittest import mock

from bot.nucleo import tiempo
from bot.nucleo.db import BaseDeDatos
from bot.sistemas import checkin


class TestCheckIn(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)

    def test_una_vez_al_dia(self):
        with mock.patch("bot.nucleo.tiempo.hoy", lambda: date(2026, 12, 1)):
            self.assertTrue(checkin.toca(self.db, "123"))
            checkin.apuntar(self.db, "123")
            self.assertFalse(checkin.toca(self.db, "123"))
            #en otra comunidad, sí
            self.assertTrue(checkin.toca(self.db, "150"))
        with mock.patch("bot.nucleo.tiempo.hoy", lambda: date(2026, 12, 2)):
            self.assertTrue(checkin.toca(self.db, "123"))

    def test_zona_horaria(self):
        tiempo.usar_zona("America/Bogota")
        self.addCleanup(tiempo.usar_zona, None)
        self.assertEqual(checkin.minutos_zona(), -300)

    def test_resultado(self):
        self.assertEqual(checkin.resultado({"api:statuscode": 0, "consecutiveCheckInDays": 4}), (True, 4))
        self.assertEqual(checkin.resultado({"api:statuscode": 0}), (True, None))
        self.assertEqual(checkin.resultado({"api:statuscode": 3102, "api:message": "ya"}), (False, None))


if __name__ == "__main__":
    unittest.main()
