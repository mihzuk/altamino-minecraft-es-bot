"""Pruebas: Recordatorios."""

import time
import unittest

from bot import comandos, textos
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class TestRecordatorios(unittest.TestCase):
    def preparar(self):
        self.db = nueva_db()

    def r(self, texto, autor="uid-1"):
        return responder(texto, autor_id=autor, autor_nick="Alex", chat_id="c", db=self.db)

    def test_pedir_un_recordatorio(self):
        self.preparar()
        self.assertEqual(self.r("!recordar 30m regar el trigo"), textos.RECORDAR_OK.format(cuando="30 min"))
        pendiente = self.db.recordatorios_pendientes("123", "uid-1")[0]
        self.assertEqual((pendiente.texto, pendiente.chat_id), ("regar el trigo", "c"))
        self.assertAlmostEqual(pendiente.cuando, time.time() + 1800, delta=5)

    def test_formato_incorrecto(self):
        self.preparar()
        for malo in ["!recordar", "!recordar 30m", "!recordar mañana regar", "!recordar 10s algo",
                     "!recordar 8d algo", "!recordar 1h " + "x" * 151]:
            self.assertEqual(self.r(malo), textos.RECORDAR_FORMATO, malo)

    def test_como_mucho_cinco(self):
        self.preparar()
        for i in range(5):
            self.r(f"!recordar {i + 1}m cosa {i}")
        self.assertEqual(self.r("!recordar 1h otra"), textos.RECORDAR_LIMITE.format(maximo=5))
        #los de otra persona no cuentan
        self.assertEqual(self.r("!recordar 1h otra", autor="uid-2"), textos.RECORDAR_OK.format(cuando="1 h"))

    def test_ver_y_olvidar(self):
        self.preparar()
        self.assertEqual(self.r("!recordatorios"), textos.RECORDATORIOS_VACIO)
        self.r("!recordar 2h segundo")
        self.r("!recordar 30m primero")
        lista = self.r("!recordatorios")
        #ordenados del más próximo al más lejano
        self.assertLess(lista.index("1. primero"), lista.index("2. segundo"))
        self.assertEqual(self.r("!olvidar 1"), textos.OLVIDAR_OK.format(texto="primero"))
        self.assertEqual([x.texto for x in self.db.recordatorios_pendientes("123", "uid-1")], ["segundo"])
        for malo in ["!olvidar", "!olvidar 0", "!olvidar 5", "!olvidar uno"]:
            self.assertEqual(self.r(malo), textos.OLVIDAR_NO, malo)

    def test_nadie_borra_los_de_otro(self):
        self.preparar()
        recordatorio = self.db.crear_recordatorio("123", "c", "uid-1", "Alex", "algo", 999)
        self.assertFalse(self.db.borrar_recordatorio(recordatorio.id, "uid-2"))
        self.assertTrue(self.db.borrar_recordatorio(recordatorio.id, "uid-1"))

    def test_no_se_manda_dos_veces(self):
        self.preparar()
        recordatorio = self.db.crear_recordatorio("123", "c", "uid-1", "Alex", "algo", 0)
        self.assertEqual([x.id for x in self.db.recordatorios_vencidos(10)], [recordatorio.id])
        self.assertTrue(self.db.marcar_recordatorio_enviado(recordatorio.id))
        self.assertFalse(self.db.marcar_recordatorio_enviado(recordatorio.id))
        self.assertEqual(self.db.recordatorios_vencidos(10), [])

    def test_el_aviso_menciona(self):
        self.preparar()
        recordatorio = self.db.crear_recordatorio("123", "c", "uid-1", "Alex", "regar el trigo", 0)
        aviso = comandos.aviso_recordatorio(recordatorio)
        self.assertEqual(aviso.menciones, ["uid-1"])
        self.assertIn("@Alex", aviso.texto)
        self.assertIn("[CB]regar el trigo", aviso.texto)


if __name__ == "__main__":
    unittest.main()
