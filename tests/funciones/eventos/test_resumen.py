"""Pruebas: ResumenSemanal."""

import asyncio
import unittest
import unittest.mock as mock

from bot import textos
from bot.nucleo import tiempo
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class TestResumenSemanal(unittest.TestCase):
    def setUp(self):
        tiempo.usar_zona("America/Bogota")
        self.db = nueva_db()

    def r(self, texto, **datos):
        respuesta = responder(texto, db=self.db, **datos)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def test_cuenta_por_semana_y_resume(self):
        from bot.funciones.eventos import resumen
        for _ in range(3):
            resumen.contar_mensaje(self.db, "123", "uid-1", "Alex")
        resumen.contar_mensaje(self.db, "123", "uid-2", "Steve")
        #otra comunidad no cuenta
        resumen.contar_mensaje(self.db, "999", "uid-3", "Zombi")
        datos = resumen.de_la_semana(self.db, "123")
        self.assertEqual([(n, m) for _, n, m in datos.activos], [("Alex", 3), ("Steve", 1)])
        self.assertEqual(datos.mensajes, 4)
        texto = self.r("!resumen")
        self.assertIn("1. Alex — 3 mensajes", texto)
        self.assertIn("4 mensajes", texto)

    def test_vacio_y_solo_staff_elige_el_chat(self):
        from bot.funciones.eventos import resumen
        self.assertEqual(self.r("!resumen"), textos.RESUMEN_VACIO)
        self.assertEqual(self.r("!resumen aquí", chat_id="c"), textos.SOLO_STAFF)
        self.assertEqual(self.r("!resumen aquí", chat_id="c", es_staff=True), textos.RESUMEN_AQUI)
        self.assertEqual(resumen.chat(self.db, "123"), "c")
        self.r("!resumen no", es_staff=True)
        self.assertIsNone(resumen.chat(self.db, "123"))

    def test_se_publica_el_domingo_por_la_tarde_una_vez(self):
        from datetime import datetime

        from bot.funciones.eventos import resumen
        resumen.poner_chat(self.db, "123", "c")
        zona = tiempo.ahora().tzinfo
        sabado = datetime(2026, 12, 5, 21, 0, tzinfo=zona)
        domingo_pronto = datetime(2026, 12, 6, 10, 0, tzinfo=zona)
        domingo_tarde = datetime(2026, 12, 6, 20, 30, tzinfo=zona)
        for momento, esperado in [(sabado, []), (domingo_pronto, []), (domingo_tarde, [("123", "c")]),
                                  (domingo_tarde, [])]:
            with mock.patch("bot.nucleo.tiempo.ahora", return_value=momento):
                self.assertEqual(resumen.toca_publicar(self.db), esperado, momento)

    def test_semana(self):
        from datetime import date

        from bot.funciones.eventos import resumen
        self.assertEqual(resumen.semana(date(2026, 11, 30)), "2026-W49")
        self.assertEqual(resumen.semana(date(2026, 12, 6)), "2026-W49")


if __name__ == "__main__":
    unittest.main()
