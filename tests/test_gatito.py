"""Pruebas de Bigotes como mascota de la comunidad (!gatito, !alimentar, !jugar, !cepillar)."""

import unittest

from bot import comandos, textos
from bot.funciones.comunidad import logros
from bot.funciones.gatito import gatito
from bot.funciones.gatito.gatito import Espera, Estado
from bot.nucleo.db import BaseDeDatos


class Base(unittest.TestCase):
    def setUp(self):
        self.ahora = [1_000_000]
        self.db = BaseDeDatos(reloj=lambda: self.ahora[0])
        self.addCleanup(self.db.cerrar)

    def esperar(self, horas):
        self.ahora[0] += int(horas * 3600)

    def c(self, texto, autor="uid-steve", nick="Steve"):
        ctx = comandos.Contexto(args=[], autor_id=autor, autor_nick=nick, com_id="123", db=self.db)
        return comandos.responder(texto, ctx)

    def pescado(self, user="uid-steve", cuantos=1):
        self.db.guardar_materiales("123", user, {"bacalao": cuantos})


class TestEstado(Base):
    def test_humor(self):
        self.assertEqual(Estado(90, 90, 90).humor, "feliz")
        self.assertEqual(Estado(60, 60, 60).humor, "normal")
        self.assertEqual(Estado(30, 30, 30).humor, "triste")
        #el hambre va antes que todo
        self.assertEqual(Estado(10, 100, 100).humor, "hambriento")

    def test_empieza_normal_y_baja_con_las_horas(self):
        inicio = gatito.estado(self.db, "123")
        self.assertEqual(inicio.humor, "normal")
        self.esperar(5)
        despues = gatito.estado(self.db, "123")
        self.assertAlmostEqual(despues.comida, inicio.comida - 5 * gatito.BAJA_POR_HORA["comida"])
        self.esperar(100)
        self.assertEqual(gatito.estado(self.db, "123"), Estado(0, 0, 0))


class TestCuidados(Base):
    def test_alimentar_necesita_pescado(self):
        self.assertEqual(self.c("!alimentar"), textos.GATITO_SIN_PESCADO)
        self.pescado()
        respuesta = self.c("!alimentar")
        self.assertIn("bacalao", respuesta)
        self.assertEqual(self.db.inventario("123", "uid-steve"), {})
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), gatito.PREMIO)
        self.assertAlmostEqual(gatito.estado(self.db, "123").comida, gatito.INICIAL + 30)

    def test_una_vez_cada_rato_por_persona(self):
        self.c("!jugar")
        self.assertTrue(self.c("!jugar").startswith("Bigotes está descansando"))
        #otra persona sí puede
        self.assertIn("Alex", self.c("!jugar", autor="uid-alex", nick="Alex"))
        self.esperar(gatito.ESPERA / 3600)
        self.assertIn("Steve", self.c("!jugar"))

    def test_no_pasa_de_100(self):
        for i in range(5):
            gatito.cuidar(self.db, "123", f"uid-{i}", None, "cepillar")
        self.assertEqual(gatito.estado(self.db, "123").pelo, 100)

    def test_feliz_da_mas_diario(self):
        self.pescado("uid-alex")
        for cuidado, quien in (("alimentar", "uid-alex"), ("jugar", "uid-alex"), ("cepillar", "uid-alex")):
            hecho = gatito.cuidar(self.db, "123", quien, "Alex", cuidado)
        self.assertTrue(hecho.despues.feliz)
        diario = self.c("!diario")
        self.assertIn(textos.DIARIO_BONO.format(bono=10), diario)
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), 60)

    def test_gatito_y_logro(self):
        texto = self.c("!gatito")
        self.assertIn("Comida: ▰", texto)
        for _ in range(20):
            self.assertNotIsInstance(gatito.cuidar(self.db, "123", "uid-steve", "Steve", "jugar"), Espera)
            self.esperar(gatito.ESPERA / 3600)
        self.assertIn("amigo-de-bigotes", [lg.clave for lg in logros.revisar(self.db, "123", "uid-steve")])
        self.db.registrar_mensaje("123", "uid-steve", "Steve")
        self.assertIn("Steve (20)", self.c("!gatito"))


if __name__ == "__main__":
    unittest.main()
