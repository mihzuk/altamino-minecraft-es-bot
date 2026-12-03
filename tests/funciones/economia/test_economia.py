"""Pruebas: Economia, EconomiaAvanzada."""

import asyncio
import unittest
import unittest.mock as mock

from bot import comandos, textos
from bot.funciones.comunidad import ranking
from tests.ayudantes import (
    contexto,
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestEconomia(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        ranking.olvidar()
        #sin misiones del día, para que los premios no cambien las cuentas
        sin_misiones = mock.patch("bot.funciones.economia.reglas_economia.misiones_del_dia", return_value=[])
        sin_misiones.start()
        self.addCleanup(sin_misiones.stop)

    def e(self, texto, autor="uid-1", nick="Alex", menciones=()):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, menciones=list(menciones))
        respuesta = comandos.responder(texto, ctx)
        if asyncio.iscoroutine(respuesta):
            respuesta = asyncio.run(respuesta)
        return respuesta

    def test_diario_y_racha(self):
        from bot.funciones.economia.reglas_economia import esmeraldas_diario
        self.assertIn("+50 esmeraldas", self.e("!diario"))
        self.assertEqual(self.e("!diario"), textos.DIARIO_YA)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 50)
        #ayer cobró: hoy la racha sube
        self.assertEqual(self.db.cobrar_diario("123", "uid-2", "S", "2026-11-28", "2026-11-27",
                                               esmeraldas_diario), (1, 50))
        self.assertEqual(self.db.cobrar_diario("123", "uid-2", "S", "2026-11-29", "2026-11-28",
                                               esmeraldas_diario), (2, 55))
        #y si falla un día, vuelve a empezar
        self.assertEqual(self.db.cobrar_diario("123", "uid-2", "S", "2026-12-01", "2026-11-30",
                                               esmeraldas_diario), (1, 50))
        self.assertEqual(esmeraldas_diario(100), esmeraldas_diario(11))

    def test_minar_y_esperar(self):
        texto = self.e("!minar")
        self.assertIn("Alex", texto)
        cosas = self.db.inventario("123", "uid-1")
        self.assertTrue(cosas)
        self.assertTrue(self.e("!minar").startswith("Aún estás descansando"))
        #otra acción tiene su propia espera
        self.assertNotIn("descansando", self.e("!pescar"))
        #lo minado sigue en el inventario después de pescar
        despues = self.db.inventario("123", "uid-1")
        for material, cantidad in cosas.items():
            self.assertGreaterEqual(despues[material], cantidad)

    def test_botin_valido(self):
        import random as azar_mod

        from bot.funciones.economia.reglas_economia import ACCIONES, MATERIALES, botin
        azar = azar_mod.Random(1)
        for accion in ACCIONES:
            for _ in range(50):
                for material, cantidad in botin(accion, azar).items():
                    self.assertIn(material, MATERIALES)
                    self.assertGreater(cantidad, 0)

    def test_leer_materiales(self):
        from bot.funciones.economia.reglas_economia import leer_material
        self.assertEqual(leer_material("Diamantes"), "diamante")
        self.assertEqual(leer_material("carbon"), "carbon")
        self.assertEqual(leer_material("CARBÓN"), "carbon")
        self.assertEqual(leer_material("pez globo"), "pez_globo")
        self.assertEqual(leer_material("tronco de roble"), "roble")
        self.assertIsNone(leer_material("netherita"))

    def test_vender(self):
        self.db.guardar_materiales("123", "uid-1", {"diamante": 2, "carbon": 5})
        self.assertEqual(self.e("!vender diamante 1"),
                         textos.VENDER_OK.format(cosas="1 Diamante", ganado="25", total="25"))
        self.assertEqual(self.e("!vender diamante 5"),
                         textos.VENDER_NO_TIENES.format(material="Diamante", tienes=1))
        self.assertEqual(self.e("!vender netherita"), textos.VENDER_FORMATO)
        #sin cantidad, todos los de ese material
        self.assertIn("5 Carbón", self.e("!vender carbón"))
        self.assertEqual(self.db.inventario("123", "uid-1"), {"diamante": 1})
        self.assertIn("1 Diamante", self.e("!vender todo"))
        self.assertEqual(self.e("!vender todo"), textos.VENDER_NADA)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 25 + 10 + 25)

    def test_una_venta_imposible_no_cambia_nada(self):
        self.db.guardar_materiales("123", "uid-1", {"diamante": 1, "carbon": 1})
        self.assertIsNone(self.db.vender("123", "uid-1", "Alex", {"diamante": (1, 25), "carbon": (9, 2)}))
        self.assertEqual(self.db.inventario("123", "uid-1"), {"carbon": 1, "diamante": 1})
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 0)

    def test_inventario_y_saldo(self):
        self.assertIn("Vacío", self.e("!inventario"))
        self.db.guardar_materiales("123", "uid-1", {"oro": 2})
        self.e("!diario")
        texto = self.e("!bolsa")
        self.assertIn("Oro — 2 (vale 16)", texto)
        self.assertIn("Esmeraldas: 50", texto)
        self.assertEqual(self.e("!esmeraldas"), textos.ESMERALDAS_TUYAS.format(cantidad="50"))
        self.db.registrar_mensaje("123", "uid-2", "Steve")
        self.assertEqual(self.e("!esmeraldas @Steve", menciones=["uid-2"]),
                         textos.ESMERALDAS_DE.format(nombre="Steve", cantidad="0"))

    def test_top_esmeraldas(self):
        self.e("!diario")
        self.e("!diario", autor="uid-2", nick="Steve")
        self.db.guardar_materiales("123", "uid-2", {"diamante": 1})
        self.e("!vender todo", autor="uid-2", nick="Steve")
        texto = self.e("!top-esmeraldas")
        self.assertLess(texto.index("Steve"), texto.index("Alex"))


class TestEconomiaAvanzada(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        for uid, nick in (("uid-1", "Alex"), ("uid-2", "Steve")):
            self.db.registrar_mensaje("123", uid, nick)
        sin_misiones = mock.patch("bot.funciones.economia.reglas_economia.misiones_del_dia", return_value=[])
        sin_misiones.start()
        self.addCleanup(sin_misiones.stop)

    def e(self, texto, autor="uid-1", nick="Alex", menciones=()):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, menciones=list(menciones),
                       bot_id="uid-bot")
        respuesta = comandos.responder(texto, ctx)
        if asyncio.iscoroutine(respuesta):
            respuesta = asyncio.run(respuesta)
        return respuesta

    def test_craftear_palos_con_cualquier_tronco(self):
        self.assertEqual(self.e("!craftear"), textos.CRAFTEAR_FORMATO)
        self.assertTrue(self.e("!craftear palos").startswith("Te falta material"))
        self.db.guardar_materiales("123", "uid-1", {"abeto": 1})
        self.assertTrue(self.e("!craftear palos").startswith("Crafteado: 4 Palo"))
        self.assertEqual(self.db.inventario("123", "uid-1"), {"palo": 4})
        #los palos no se venden
        self.assertEqual(self.e("!vender palos"), textos.VENDER_SIN_PRECIO.format(material="Palo"))
        self.assertEqual(self.e("!vender todo"), textos.VENDER_NADA)

    def test_craftear_una_herramienta(self):
        self.db.guardar_materiales("123", "uid-1", {"hierro": 3, "palo": 2, "carbon": 1})
        self.assertIn("Pico de hierro", self.e("!craftear pico de hierro"))
        self.assertEqual(self.db.herramientas("123", "uid-1"), {"pico_hierro"})
        self.assertEqual(self.db.inventario("123", "uid-1"), {"carbon": 1})
        self.db.guardar_materiales("123", "uid-1", {"hierro": 3, "palo": 2})
        self.assertEqual(self.e("!craftear pico de hierro"),
                         textos.CRAFTEAR_YA_LA_TIENES.format(herramienta="Pico de hierro"))
        self.assertIn("ya la tienes", self.e("!recetas"))
        self.assertIn("Pico de hierro", self.e("!inventario"))
        self.assertIn("con Pico de hierro", self.e("!minar"))

    def test_las_herramientas_mejoran_el_botin(self):
        import random as azar_mod

        from bot.funciones.economia.reglas_economia import botin, mejor_herramienta
        self.assertEqual(mejor_herramienta("minar", {"pico_piedra", "pico_diamante", "cana"}), "pico_diamante")
        self.assertIsNone(mejor_herramienta("talar", {"pico_piedra"}))

        def diamantes(herramienta):
            azar = azar_mod.Random(7)
            return sum(botin("minar", azar, herramienta).get("diamante", 0) for _ in range(3000))

        self.assertGreater(diamantes("pico_diamante"), diamantes(None))

    def test_dar(self):
        self.e("!diario")
        self.assertEqual(self.e("!dar"), textos.DAR_FORMATO)
        self.assertEqual(self.e("!dar @Alex 5", menciones=["uid-1"]), textos.DAR_A_TI_MISMO)
        respuesta = self.e("!dar @Steve 20", menciones=["uid-2"])
        self.assertEqual(respuesta.menciones, ["uid-2"])
        self.assertEqual((self.db.esmeraldas("123", "uid-1"), self.db.esmeraldas("123", "uid-2")), (30, 20))
        self.assertEqual(self.e("!dar @Steve 999", menciones=["uid-2"]),
                         textos.DAR_NO_TIENES.format(cosa="esmeraldas"))
        self.db.guardar_materiales("123", "uid-1", {"pez_globo": 2})
        self.e("!dar @Steve 2 pez globo", menciones=["uid-2"])
        self.assertEqual(self.db.inventario("123", "uid-2"), {"pez_globo": 2})
        self.assertEqual(self.db.inventario("123", "uid-1"), {})

    def test_tienda_titulo_y_mascota(self):
        self.assertIn("Lobo (lobo)", self.e("!tienda"))
        self.assertEqual(self.e("!comprar"), textos.COMPRAR_FORMATO)
        self.assertTrue(self.e("!comprar lobo").startswith("Lobo cuesta"))
        #le doy esmeraldas directamente para no depender del diario
        with self.db._con:
            self.db._con.execute("UPDATE usuarios SET esmeraldas = 1000 WHERE user_id = 'uid-1'")
        self.assertEqual(self.e("!comprar lobo"), textos.COMPRAR_MASCOTA.format(nombre="Lobo"))
        self.assertEqual(self.e("!comprar lobo"), textos.COMPRAR_YA.format(nombre="Lobo"))
        self.assertEqual(self.e("!comprar aprendiz de minero"),
                         textos.COMPRAR_TITULO.format(nombre="Aprendiz de aventurero"))
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 1000 - 500 - 150)
        self.assertIn("lobo", self.e("!mascota"))
        self.assertIn("Aprendiz de aventurero", self.e("!titulo"))
        self.assertEqual(self.e("!titulo leyenda"), textos.NO_LO_TIENES)
        perfil = self.e("!perfil")
        self.assertIn("Aprendiz de aventurero", perfil)
        self.assertIn("Lobo", perfil)
        self.assertEqual(self.e("!titulo quitar"), textos.QUITADO)
        self.assertNotIn("Aprendiz de aventurero", self.e("!perfil"))

    def test_mercado(self):
        self.db.guardar_materiales("123", "uid-1", {"diamante": 5})
        self.assertEqual(self.e("!mercado vender diamante 3"), textos.MERCADO_FORMATO)
        puesta = self.e("!mercado vender diamante 3 100")
        self.assertIn("#1", puesta)
        self.assertEqual(self.db.inventario("123", "uid-1"), {"diamante": 2})
        self.assertIn("3 Diamante por 100", self.e("!mercado"))
        self.assertEqual(self.e("!mercado comprar 1"), textos.MERCADO_PROPIA)
        #Steve no tiene esmeraldas
        self.assertTrue(self.e("!mercado comprar 1", autor="uid-2", nick="Steve").startswith("3 Diamante cuesta"))
        with self.db._con:
            self.db._con.execute("UPDATE usuarios SET esmeraldas = 150 WHERE user_id = 'uid-2'")
        vendida = self.e("!mercado comprar 1", autor="uid-2", nick="Steve")
        self.assertEqual(vendida.menciones, ["uid-1"])
        self.assertEqual(self.db.inventario("123", "uid-2"), {"diamante": 3})
        self.assertEqual((self.db.esmeraldas("123", "uid-1"), self.db.esmeraldas("123", "uid-2")), (95, 50))  #el vendedor cobra menos la comisión del 5 %
        self.assertEqual(self.e("!mercado comprar 1", autor="uid-2", nick="Steve"), textos.MERCADO_NO_EXISTE)

    def test_mercado_quitar_y_limite(self):
        self.db.guardar_materiales("123", "uid-1", {"carbon": 10})
        for _ in range(3):
            self.e("!mercado vender carbon 1 5")
        self.assertEqual(self.e("!mercado vender carbon 1 5"), textos.MERCADO_LIMITE.format(maximo=3))
        self.assertEqual(self.e("!mercado quitar 1", autor="uid-2", nick="Steve"), textos.MERCADO_NO_ES_TUYA)
        self.assertEqual(self.e("!mercado quitar 1"), textos.MERCADO_QUITADA.format(cosa="1 Carbón"))
        self.assertEqual(self.db.inventario("123", "uid-1"), {"carbon": 8})


if __name__ == "__main__":
    unittest.main()
