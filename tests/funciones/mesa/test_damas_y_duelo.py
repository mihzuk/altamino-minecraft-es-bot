"""Pruebas: DamasYDuelo."""

import unittest

from tests.ayudantes import (
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestDamasYDuelo(unittest.TestCase):
    def jugadores(self):
        from bot.funciones.mesa.partidas import Jugador
        return [Jugador("uid-1", "Alex"), Jugador("uid-2", "Steve")]

    def damas(self, casillas):
        """Unas damas con las piezas que se digan: {"c3": "M", "d4": "m", ...}."""
        from bot.funciones.mesa.partidas import Damas
        from bot.funciones.mesa.partidas.damas import _indice
        p = Damas(self.jugadores())
        p.casillas = ["."] * 64
        for nombre, pieza in casillas.items():
            p.casillas[_indice(nombre)] = pieza
        return p

    def test_salida_y_movimientos_simples(self):
        from bot.funciones.mesa.partidas import Damas
        p = Damas(self.jugadores())
        #7 movimientos posibles al empezar
        self.assertEqual(len(p.legales()), 7)
        self.assertTrue(p.jugar("uid-1", "c3d4").valida)
        #hacia atrás no
        self.assertEqual(p.jugar("uid-2", "f6e7").error, "Ese movimiento no vale.")

    def test_capturar_es_obligatorio_y_en_cadena(self):
        from bot.funciones.mesa.partidas.damas import _indice
        p = self.damas({"c3": "M", "d4": "m", "f6": "m", "a7": "m"})
        self.assertIn("tienes que hacerlo", p.jugar("uid-1", "c3b4").error)
        #si puede seguir capturando, tiene que seguir
        self.assertIn("tienes que hacerlo", p.jugar("uid-1", "c3e5").error)
        resultado = p.jugar("uid-1", "c3e5g7")
        self.assertTrue(resultado.valida)
        self.assertEqual(p.casillas[_indice("d4")], ".")
        self.assertEqual(p.casillas[_indice("f6")], ".")

    def test_corona_y_la_dama_vuela(self):
        from bot.funciones.mesa.partidas.damas import _indice
        p = self.damas({"b6": "M", "h8": "m", "a3": "m"})
        p.jugar("uid-1", "b6c7")
        p.jugar("uid-2", "h8g7")
        p.jugar("uid-1", "c7d8")
        self.assertEqual(p.casillas[_indice("d8")], "D")
        self.assertTrue(p.jugar("uid-2", "a3b2").valida)
        #la dama se mueve varias casillas de una vez
        self.assertTrue(p.jugar("uid-1", "d8h4").valida)

    def test_gana_quien_deja_al_otro_sin_piezas(self):
        p = self.damas({"c3": "M", "d4": "m"})
        final = p.jugar("uid-1", "c3e5")
        self.assertTrue(final.terminada)
        self.assertEqual(final.ganador.user_id, "uid-1")
        #una imagen JPEG empieza siempre por estos dos bytes
        self.assertTrue(p.imagen().startswith(bytes([0xFF, 0xD8])))

    def test_duelo(self):
        import random as azar_mod

        from bot.funciones.mesa.partidas import Duelo
        p = Duelo(self.jugadores(), azar=azar_mod.Random(3))
        self.assertIsNone(p.jugar("uid-1", "hola"))
        self.assertTrue(p.jugar("uid-1", "atacar").valida)
        self.assertLess(p.vida[1], 20)
        self.assertTrue(p.jugar("uid-2", "curar").valida)
        self.assertTrue(p.jugar("uid-1", "defender").valida)
        self.assertIn("Alex", p.tablero())
        #sin pociones no se puede curar
        p.curas[1] = 0
        self.assertEqual(p.jugar("uid-2", "curar").error, "Ya no te quedan pociones de curación.")
        #a fuerza de atacar, alguien gana
        resultado = None
        for _ in range(100):
            resultado = p.jugar(p.jugador_actual.user_id, "atacar")
            if resultado.terminada:
                break
        self.assertTrue(resultado.terminada)
        self.assertIsNotNone(resultado.ganador)

    def test_duelo_con_herramientas(self):
        from bot.funciones.mesa.partidas import Duelo
        db = nueva_db()
        db.craftear("123", "uid-1", {}, None, "pico_hierro")
        db.craftear("123", "uid-1", {}, None, "cana")
        p = Duelo(self.jugadores())
        p.preparar(db, "123")
        self.assertEqual(p.extra, [2, 0])


if __name__ == "__main__":
    unittest.main()
