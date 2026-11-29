"""Pruebas de comandos, anti-spam y config. No necesitan tener altamino instalado.

Ejecutar desde la raíz del proyecto:
    python -m unittest
"""

import os
import re
import tempfile
import unittest
from unittest import mock

from bot import comandos, textos
from bot.antispam import Limitador
from bot.config import cargar_env


class TestComandos(unittest.TestCase):
    def test_comandos_conocidos(self):
        self.assertEqual(comandos.responder("!ayuda"), textos.AYUDA)
        self.assertEqual(comandos.responder("!reglas"), textos.REGLAS)
        self.assertIn(comandos.responder("!consejo"), textos.CONSEJOS)
        self.assertEqual(comandos.responder("!creeper"), textos.CREEPER)

    def test_dado_entre_1_y_6(self):
        for _ in range(50):
            numero = int(re.search(r"\d+",comandos.responder("!dado")).group())
            self.assertTrue(1 <= numero <= 6)

    def test_mayusculas_y_argumentos(self):
        self.assertEqual(comandos.responder("!AYUDA"), textos.AYUDA)
        self.assertEqual(comandos.responder("!ayuda por favor"), textos.AYUDA)

    def test_no_son_comandos(self):
        for texto in ["!r", "!", "hola", "", None, "ayuda", "!desconocido"]:
            self.assertIsNone(comandos.responder(texto), texto)

    def test_la_ayuda_lista_todos_los_comandos(self):
        #si añado un comando y me olvido de ponerlo en la ayuda, esta prueba falla
        for nombre in comandos.COMANDOS:
            self.assertIn(textos.PREFIJO + nombre, textos.AYUDA)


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


class TestConfig(unittest.TestCase):
    def test_quita_comillas(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, ".env")
            with open(ruta, "w", encoding="utf-8") as archivo:
                archivo.write('#comentario\nPRUEBA_A="con comillas"\nPRUEBA_B=sin comillas\n')
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("PRUEBA_A", None)
                os.environ.pop("PRUEBA_B", None)
                cargar_env(ruta)
                self.assertEqual(os.environ["PRUEBA_A"], "con comillas")
                self.assertEqual(os.environ["PRUEBA_B"], "sin comillas")


if __name__ == "__main__":
    unittest.main()
