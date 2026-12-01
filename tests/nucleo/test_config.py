import os
import tempfile
import unittest

from bot.nucleo.config import recuperar_db_mal_nombrada


def escribir(ruta, texto):
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(texto)


def leer(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        return archivo.read()


class PruebasDbMalNombrada(unittest.TestCase):
    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(self.carpeta.cleanup)
        self.buena = os.path.join(self.carpeta.name, "bot.db")
        self.erronea = os.path.join(self.carpeta.name, "bot.nucleo.db")

    def recuperar(self):
        return recuperar_db_mal_nombrada(self.buena, self.erronea)

    def test_sin_la_erronea_no_toca_nada(self):
        escribir(self.buena, "vieja")
        self.assertIsNone(self.recuperar())
        self.assertEqual(leer(self.buena), "vieja")

    def test_la_erronea_pasa_a_ser_la_buena(self):
        escribir(self.erronea, "nueva")
        self.assertIsNotNone(self.recuperar())
        self.assertEqual(leer(self.buena), "nueva")
        self.assertFalse(os.path.exists(self.erronea))

    def test_la_anterior_se_guarda_sin_borrarla(self):
        escribir(self.buena, "vieja")
        escribir(self.erronea, "nueva")
        aviso = self.recuperar()
        guardada = os.path.join(self.carpeta.name, "bot-hasta-29-11.db")
        self.assertEqual(leer(self.buena), "nueva")
        self.assertEqual(leer(guardada), "vieja")
        self.assertIn("bot-hasta-29-11.db", aviso)

    def test_no_pisa_una_copia_guardada_antes(self):
        escribir(os.path.join(self.carpeta.name, "bot-hasta-29-11.db"), "más vieja")
        escribir(self.buena, "vieja")
        escribir(self.erronea, "nueva")
        self.recuperar()
        self.assertEqual(leer(os.path.join(self.carpeta.name, "bot-hasta-29-11.db")), "más vieja")
        self.assertEqual(leer(os.path.join(self.carpeta.name, "bot-hasta-29-11-2.db")), "vieja")


if __name__ == "__main__":
    unittest.main()
