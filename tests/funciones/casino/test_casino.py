"""Pruebas: Casino."""

import unittest
import unittest.mock as mock

from bot import textos
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class TestCasino(unittest.TestCase):
    def setUp(self):
        from bot.funciones.mesa.partidas.blackjack import GestorBlackjack
        self.db = nueva_db()
        self.db.pagar_esmeraldas("123", "uid-1", "Alex", 100)
        self.blackjack = GestorBlackjack()

    def c(self, texto):
        return responder(texto, db=self.db, autor_id="uid-1", autor_nick="Alex", chat_id="c",
                         blackjack=self.blackjack)

    def test_la_casa_gana_un_poco(self):
        from bot.funciones.mesa.partidas import casino
        self.assertTrue(0.8 < casino.esperanza_tragaperras() < 1)
        self.assertTrue(0.5 < casino.esperanza_rasca() < 1)

    def test_tragaperras(self):
        from bot.funciones.mesa.partidas.casino import Tirada
        with mock.patch("bot.funciones.mesa.partidas.casino.tragaperras", return_value=Tirada(["Oro"] * 3, 120)):
            texto = self.c("!tragaperras 10")
        self.assertIn("Ganas 120", texto)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 210)
        self.assertEqual(self.c("!tragaperras 5000"), textos.APUESTA_MALA.format(minimo=5, maximo=1000))
        self.assertEqual(self.c("!tragaperras 999"), textos.SIN_FONDOS.format(cantidad=999))

    def test_rueda_una_vez_al_dia(self):
        self.assertIn("gira la rueda", self.c("!rueda"))
        self.assertGreater(self.db.esmeraldas("123", "uid-1"), 100)
        self.assertTrue(self.c("!rueda").startswith("Ya has girado la rueda hoy"))

    def test_rasca(self):
        with mock.patch("bot.funciones.mesa.partidas.casino.rasca", return_value=0):
            self.assertIn("vacío", self.c("!rasca"))
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 80)

    def test_valor_de_las_manos(self):
        from bot.funciones.mesa.partidas.blackjack import es_blackjack, valor
        self.assertEqual(valor(["A♠", "K♥"]), 21)
        self.assertTrue(es_blackjack(["A♠", "K♥"]))
        self.assertEqual(valor(["A♠", "A♥", "9♦"]), 21)
        self.assertEqual(valor(["K♠", "Q♥", "5♦"]), 25)

    def test_blackjack(self):
        from bot.funciones.casino import comandos as cmd_casino
        #un mazo preparado: el jugador recibe 10 y 6, la banca 10 y 7; al pedir sale un 5 (21)
        mazo = ["5♣", "7♦", "10♥", "6♠", "10♣"]
        with mock.patch.object(self.blackjack._azar, "shuffle", lambda m: m.__init__(mazo)):
            texto = self.c("!blackjack 50")
        self.assertIn("pedir o plantarse", texto)
        self.assertEqual(self.c("!blackjack 10"), textos.BLACKJACK_EN_MARCHA)
        #pedir: 10 + 6 + 5 = 21, se planta solo y gana a 17
        final = cmd_casino.jugar_blackjack(self.db, self.blackjack, "123", "c", "uid-1", "Alex", "pedir")
        self.assertIn("Ganas", final)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 150)
        self.assertIsNone(self.blackjack.activa("c", "uid-1"))
        #un mensaje normal no cuenta como jugada
        self.assertIsNone(cmd_casino.jugar_blackjack(self.db, self.blackjack, "123", "c", "uid-1", "Alex", "pedir"))

    def test_blackjack_pasarse(self):
        from bot.funciones.casino import comandos as cmd_casino
        mazo = ["K♣", "7♦", "10♥", "6♠", "10♣"]
        with mock.patch.object(self.blackjack._azar, "shuffle", lambda m: m.__init__(mazo)):
            self.c("!blackjack 50")
        final = cmd_casino.jugar_blackjack(self.db, self.blackjack, "123", "c", "uid-1", "Alex", "pido")
        self.assertIn("Gana Bigotes", final)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 50)


if __name__ == "__main__":
    unittest.main()
