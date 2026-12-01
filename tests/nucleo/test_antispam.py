"""Pruebas: Antispam."""

import unittest

from bot.nucleo.antispam import Limitador
from tests.ayudantes import tearDownModule  # noqa: F401


class TestAntispam(unittest.TestCase):
    def test_espera_entre_usos(self):
        ahora = [100.0]
        limite = Limitador(3, reloj=lambda: ahora[0])
        self.assertTrue(limite.permitir("chat", "steve"))
        ahora[0] += 1
        self.assertFalse(limite.permitir("chat", "steve"))
        ahora[0] += 3
        self.assertTrue(limite.permitir("chat", "steve"))

    def test_cada_usuario_y_chat_por_separado(self):
        limite = Limitador(3, reloj=lambda: 100.0)
        self.assertTrue(limite.permitir("chat", "steve"))
        self.assertTrue(limite.permitir("chat", "alex"))
        self.assertTrue(limite.permitir("otro-chat", "steve"))
        self.assertFalse(limite.permitir("chat", "steve"))

    def test_limpia_entradas_viejas(self):
        ahora = [0.0]
        limite = Limitador(3, reloj=lambda: ahora[0])
        for i in range(1001):
            limite.permitir("chat", i)
        ahora[0] += 10
        limite.permitir("chat", "nuevo")
        self.assertEqual(len(limite._ultimo), 1)


if __name__ == "__main__":
    unittest.main()
