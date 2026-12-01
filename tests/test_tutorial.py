"""Pruebas de los primeros pasos (!empezar)."""

import unittest

from bot import comandos, textos
from bot.funciones.ayuda import tutorial
from bot.funciones.coleccion import coleccion
from bot.funciones.gatito import gatito
from bot.funciones.perfil import apariencia
from bot.nucleo.db import BaseDeDatos


class TestTutorial(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)

    def c(self, texto):
        ctx = comandos.Contexto(args=[], autor_id="uid-steve", autor_nick="Steve", com_id="123", db=self.db)
        return comandos.responder(texto, ctx)

    def hechos(self):
        return [paso.clave for paso, hecho in tutorial.progreso(self.db, "123", "uid-steve") if hecho]

    def test_cada_paso_tiene_su_comando(self):
        for paso in tutorial.PASOS:
            self.assertIn(paso.comando.split()[0], comandos.COMANDOS, paso.clave)

    def test_se_marcan_solos(self):
        self.assertEqual(self.hechos(), [])
        self.assertIn("0 de 7", self.c("!empezar"))
        self.c("!diario")
        self.c("!minar")
        self.assertEqual(self.hechos(), ["diario", "materiales"])
        texto = self.c("!empezar")
        self.assertIn("2 de 7", texto)
        self.assertIn("✓ Cobra tu recompensa diaria", texto)
        self.assertIn("◆ Encuentra tu primer mob", texto)

    def test_premio_al_acabar_una_vez(self):
        self.c("!diario")
        self.c("!minar")
        self.db.craftear("123", "uid-steve", {}, None, "pico_piedra")
        coleccion.guardar(self.db, "123", "uid-steve", coleccion.catalogo()["zombi"], False)
        gatito.cuidar(self.db, "123", "uid-steve", "Steve", "jugar")
        self.db.dar_gracias("123", "uid-steve", "uid-alex", "Alex", "2026-11-30")
        self.assertFalse(tutorial.cobrar(self.db, "123", "uid-steve", "Steve"))
        self.db.pagar_esmeraldas("123", "uid-steve", "Steve", 1000)
        self.c("!comprar pollito")
        antes = self.db.esmeraldas("123", "uid-steve")
        self.assertEqual(self.c("!empezar"), textos.TUTORIAL_PREMIO.format(premio="250"))
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), antes + tutorial.PREMIO)
        self.assertTrue(apariencia.tiene(self.db, "123", "uid-steve", tutorial.TITULO))
        self.assertEqual(self.c("!empezar"), textos.TUTORIAL_HECHO)
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), antes + tutorial.PREMIO)

    def test_sale_en_la_ayuda_y_la_bienvenida(self):
        self.assertIn("!empezar", textos.AYUDA)
        self.assertIn("!empezar", textos.bienvenida_muro("Alex", [], "", [], []))


if __name__ == "__main__":
    unittest.main()
