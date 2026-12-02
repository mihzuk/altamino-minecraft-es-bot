"""Pruebas de !estadisticas (staff)."""

import unittest
from contextlib import contextmanager
from datetime import date, datetime
import unittest.mock as mock

from bot import comandos, textos
from bot.funciones.eventos import resumen
from bot.funciones.staff import estadisticas
from bot.funciones.staff.estadisticas import Estadisticas
from bot.nucleo.db import BaseDeDatos


@contextmanager
def momento(dia: datetime):
    """El reloj de la comunidad parado en ese momento."""
    with mock.patch("bot.nucleo.tiempo.ahora", lambda: dia), mock.patch("bot.nucleo.tiempo.hoy", lambda: dia.date()):
        yield


class TestEstadisticas(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)

    def escribir(self, cuando: datetime, user: str, veces: int = 1):
        with momento(cuando):
            for _ in range(veces):
                resumen.contar_mensaje(self.db, "123", user, user.upper())

    def test_comparada_con_la_semana_pasada(self):
        self.escribir(datetime(2026, 11, 24, 10), "uid-a", 10)
        self.escribir(datetime(2026, 12, 1, 18), "uid-a", 12)
        self.escribir(datetime(2026, 12, 2, 18), "uid-b", 3)
        self.escribir(datetime(2026, 12, 2, 9), "uid-b", 1)
        with momento(datetime(2026, 12, 3, 12)):
            e = estadisticas.calcular(self.db, "123")
        self.assertEqual((e.mensajes, e.mensajes_antes, e.personas, e.personas_antes), (16, 10, 2, 1))
        self.assertEqual(e.hora_punta, 18)
        self.assertEqual(e.activos, [("UID-A", 12), ("UID-B", 4)])
        self.assertEqual(Estadisticas.cambio(16, 10), 60)
        self.assertIsNone(Estadisticas.cambio(5, 0))

    def test_comando_solo_staff(self):
        def responder(staff):
            ctx = comandos.Contexto(args=[], autor_id="uid-a", autor_nick="A", com_id="123", db=self.db,
                                    es_staff=staff)
            return comandos.responder("!estadisticas", ctx)

        self.assertEqual(responder(False), textos.SOLO_STAFF)
        self.escribir(datetime.combine(date.today(), datetime.min.time()).replace(hour=20), "uid-a", 3)
        texto = responder(True)
        self.assertIn("Mensajes: ", texto)
        self.assertIn("Clanes: 0", texto)


if __name__ == "__main__":
    unittest.main()
