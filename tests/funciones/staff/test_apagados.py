"""Pruebas: las secciones y los comandos que el staff apaga en su comunidad (!comandos)."""

import unittest

from bot import textos
from bot.funciones.ayuda import secciones
from bot.funciones.staff import apagados
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class PruebasApagados(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()

    def c(self, texto, staff=True):
        return responder(texto, db=self.db, es_staff=staff, apagados=apagados.de(self.db, "123"))

    def test_solo_el_staff(self):
        self.assertEqual(self.c("!comandos apagar casino", staff=False), textos.SOLO_STAFF)

    def test_apagar_una_seccion(self):
        self.assertIn("✅ casino", self.c("!comandos"))
        self.assertIn("❌ apagado", self.c("!comandos apagar casino"))
        self.assertIn("❌ casino", self.c("!comandos"))
        #sus comandos no se pueden usar y no salen en la ayuda
        self.assertEqual(self.c("!rueda"), textos.APAGADO)
        self.assertEqual(self.c("!ayuda-casino"), textos.NO_EN_ESTA_COMUNIDAD)
        self.assertNotIn("casino", self.c("!ayuda"))
        #lo demás sigue igual
        self.assertNotEqual(self.c("!dado"), textos.APAGADO)
        self.assertIn("✅ encendido", self.c("!comandos encender casino"))
        self.assertNotEqual(self.c("!rueda"), textos.APAGADO)

    def test_apagar_un_comando_suelto(self):
        self.c("!comandos apagar ruleta")
        self.assertEqual(self.c("!ruleta"), textos.APAGADO)
        self.assertIn("!ruleta", self.c("!comandos"))
        juegos = self.c("!ayuda-juegos")
        self.assertNotIn("a ver qué te toca", juegos)
        self.assertIn("preguntas del tema", juegos)
        #con tilde, mayúsculas o el ! delante también vale
        self.c("!comandos encender !RULETA")
        self.assertNotEqual(self.c("!ruleta"), textos.APAGADO)

    def test_un_comando_de_una_seccion_apagada(self):
        self.c("!comandos apagar casino")
        self.assertIn("encender casino", self.c("!comandos encender rueda"))
        self.assertEqual(self.c("!rueda"), textos.APAGADO)

    def test_lo_del_staff_y_lo_que_no_existe_no_se_apaga(self):
        for nombre in ("config", "comandos", "ayuda", "empezar", "estado", "regla", "inventado"):
            self.assertIn("No puedo apagar", self.c(f"!comandos apagar {nombre}"), nombre)
        self.assertEqual(apagados.guardados(self.db, "123"), [])
        self.assertEqual(self.c("!config", staff=True) is not None, True)

    def test_con_tilde(self):
        self.assertIn("❌ apagado", self.c("!comandos apagar Economía"))
        self.assertEqual(self.c("!diario"), textos.APAGADO)

    def test_cada_comunidad_lo_suyo(self):
        self.c("!comandos apagar casino")
        self.assertEqual(apagados.de(self.db, "150"), frozenset())
        self.assertIn("rueda", apagados.de(self.db, "123"))

    def test_las_secciones_filtradas(self):
        apagadas = frozenset({"casino", "ruleta"})
        del_tema = secciones.secciones_de(apagados=apagadas)
        self.assertNotIn("casino", del_tema)
        comandos = {fila[0] for _, _, filas in del_tema.values() for fila in filas}
        self.assertNotIn("!ruleta", comandos)
        self.assertIn("!trivia", comandos)


class PruebasLoAutomatico(unittest.TestCase):
    def test_los_jefes_apagados_no_aparecen_solos(self):
        import random

        from bot.funciones.jefes import jefes
        db = nueva_db()
        jefes.poner_chat(db, "123", "chat-1")

        class MuchaGente:
            def personas(self, chat_id, segundos):
                return 50

        #con la probabilidad al máximo, aparecería seguro
        sucesos = jefes.revisar(db, MuchaGente(), 10 ** 9, random.Random(1), encendido=lambda com_id: False)
        self.assertEqual(sucesos, [])


if __name__ == "__main__":
    unittest.main()
