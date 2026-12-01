"""Pruebas de la granja (!granja, !plantar, !cosechar)."""

import random
import unittest

from bot import comandos, textos
from bot.funciones.comunidad import logros
from bot.funciones.economia import reglas_economia
from bot.funciones.granja import granja
from bot.funciones.granja.granja import CULTIVOS
from bot.nucleo.db import BaseDeDatos


class TestGranja(unittest.TestCase):
    def setUp(self):
        self.ahora = [1_000_000]
        self.db = BaseDeDatos(reloj=lambda: self.ahora[0])
        self.addCleanup(self.db.cerrar)
        self.db.pagar_esmeraldas("123", "uid-steve", "Steve", 1000)

    def c(self, texto):
        ctx = comandos.Contexto(args=[], autor_id="uid-steve", autor_nick="Steve", com_id="123", db=self.db)
        return comandos.responder(texto, ctx)

    def esperar(self, horas):
        self.ahora[0] += int(horas * 3600)

    def test_cultivos_bien_hechos(self):
        for clave, cultivo in CULTIVOS.items():
            precio = reglas_economia.MATERIALES[clave].precio
            media = precio * sum(cultivo.cosecha) / 2
            #de media, lo cosechado vale más que las semillas
            self.assertGreater(media, cultivo.semillas, clave)
            self.assertEqual(granja.buscar(reglas_economia.MATERIALES[clave].nombre), clave)
        self.assertEqual(granja.buscar("patatas"), "patata")
        self.assertEqual(granja.buscar("sandía"), "sandia")
        self.assertIsNone(granja.buscar("diamante"))

    def test_plantar_esperar_y_cosechar(self):
        self.assertEqual(self.c("!plantar"), textos.PLANTAR_FORMATO)
        self.assertTrue(self.c("!plantar trigo").startswith("Plantas Trigo en la parcela 1"))
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), 1000 - CULTIVOS["trigo"].semillas)
        self.assertEqual(self.c("!cosechar"), textos.COSECHAR_NADA)
        self.assertIn("1. Trigo: listo en", self.c("!granja"))
        self.esperar(CULTIVOS["trigo"].horas)
        self.assertIn("¡listo para cosechar!", self.c("!granja"))
        self.assertIn("Trigo", self.c("!cosechar"))
        trigo = self.db.inventario("123", "uid-steve")["trigo"]
        self.assertTrue(CULTIVOS["trigo"].cosecha[0] <= trigo <= CULTIVOS["trigo"].cosecha[1])
        self.assertIn("1. Vacía", self.c("!granja"))
        #y se vende como cualquier material
        self.assertTrue(self.c("!vender trigo").startswith("Vendido"))

    def test_parcelas_limitadas_y_sin_dinero(self):
        for _ in range(granja.PARCELAS):
            self.c("!plantar sandía")
        self.assertEqual(self.c("!plantar trigo"), textos.PLANTAR_SIN_SITIO)
        pobre = BaseDeDatos()
        self.addCleanup(pobre.cerrar)
        ctx = comandos.Contexto(args=[], autor_id="uid-x", autor_nick="X", com_id="123", db=pobre)
        self.assertTrue(comandos.responder("!plantar calabaza", ctx).startswith("Las semillas de Calabaza"))

    def test_solo_se_cosecha_lo_listo_y_logro(self):
        self.c("!plantar trigo")
        self.c("!plantar sandía")
        self.esperar(CULTIVOS["trigo"].horas)
        recogido = granja.cosechar(self.db, "123", "uid-steve", random.Random(1))
        self.assertEqual(set(recogido), {"trigo"})
        self.assertEqual([p.cultivo for p in granja.parcelas(self.db, "123", "uid-steve")], [None, "sandia", None])
        for _ in range(12):
            self.c("!plantar trigo")
            self.c("!plantar trigo")
            self.esperar(CULTIVOS["trigo"].horas)
            self.c("!cosechar")
        self.assertIn("granjero", [lg.clave for lg in logros.revisar(self.db, "123", "uid-steve")])


if __name__ == "__main__":
    unittest.main()
