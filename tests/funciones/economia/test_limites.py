"""Pruebas del equilibrio de la economía: límite diario de !dar y comisión del mercado."""

import asyncio
import unittest
import unittest.mock as mock

from bot import comandos, textos
from bot.funciones.economia import reglas_economia
from bot.nucleo.db import BaseDeDatos


class TestLimites(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)
        self.db.pagar_esmeraldas("123", "uid-steve", "Steve", 5000)
        self.db.registrar_mensaje("123", "uid-alex", "Alex")

    def c(self, texto, autor="uid-steve", nick="Steve", menciones=()):
        ctx = comandos.Contexto(args=[], autor_id=autor, autor_nick=nick, com_id="123", db=self.db,
                                menciones=list(menciones))
        respuesta = comandos.responder(texto, ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def test_limite_diario_de_dar(self):
        maximo = reglas_economia.MAX_REGALO_AL_DIA
        self.c(f"!dar @Alex {maximo - 100}", menciones=["uid-alex"])
        self.assertEqual(self.c("!dar @Alex 200", menciones=["uid-alex"]),
                         textos.DAR_LIMITE.format(maximo="1.000", queda="100"))
        self.assertIsInstance(self.c("!dar @Alex 100", menciones=["uid-alex"]), comandos.Respuesta)
        self.assertEqual(self.db.esmeraldas("123", "uid-alex"), maximo)
        #al día siguiente se puede otra vez
        with mock.patch("bot.funciones.economia.comandos._hoy", lambda: "2099-01-01"):
            self.assertIsInstance(self.c("!dar @Alex 100", menciones=["uid-alex"]), comandos.Respuesta)

    def test_los_materiales_cuentan_por_lo_que_valen(self):
        #50 diamantes valen 1.250 esmeraldas: más de lo que se puede regalar en un día
        self.db.guardar_materiales("123", "uid-steve", {"diamante": 50})
        self.assertTrue(self.c("!dar @Alex 50 diamante", menciones=["uid-alex"]).startswith("Cada día"))
        self.assertIsInstance(self.c("!dar @Alex 40 diamante", menciones=["uid-alex"]), comandos.Respuesta)

    def test_comision_del_mercado(self):
        self.assertEqual(reglas_economia.comision(100), 5)
        self.assertEqual(reglas_economia.comision(3), 1)
        self.assertEqual(reglas_economia.comision(0), 0)
        self.db.guardar_materiales("123", "uid-alex", {"diamante": 1})
        self.c("!mercado vender diamante 1 200", autor="uid-alex", nick="Alex")
        numero = self.db.ofertas("123")[0].id
        vendida = self.c(f"!mercado comprar {numero}")
        self.assertIn("recibe 190", vendida.texto)
        self.assertEqual(self.db.esmeraldas("123", "uid-alex"), 190)
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), 4800)


if __name__ == "__main__":
    unittest.main()
