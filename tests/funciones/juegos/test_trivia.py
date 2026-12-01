"""Pruebas: Trivia."""

import unittest

from bot import textos
from bot.funciones.juegos.trivia import PREGUNTAS, GestorTrivia, interpretar
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
    top,
)


class TestTrivia(unittest.TestCase):
    def test_una_partida_por_chat(self):
        gestor = GestorTrivia()
        self.assertIsNotNone(gestor.empezar("c"))
        self.assertIsNone(gestor.empezar("c"))
        self.assertIsNotNone(gestor.empezar("otro"))

    def test_solo_vale_el_primer_intento(self):
        gestor = GestorTrivia()
        partida = gestor.empezar("c")
        mala = next(letra for letra in "abcd" if letra != partida.letra_correcta)
        self.assertFalse(gestor.responder("c", "u1", mala))
        #el mismo usuario ya no puede volver a probar
        self.assertIsNone(gestor.responder("c", "u1", partida.letra_correcta))
        self.assertTrue(gestor.responder("c", "u2", partida.letra_correcta.upper() + ")"))
        self.assertIsNone(gestor.activa("c"))

    def test_lo_que_no_es_una_letra_no_cuenta(self):
        gestor = GestorTrivia()
        gestor.empezar("c")
        self.assertIsNone(gestor.responder("c", "u1", "hola"))
        self.assertIsNone(gestor.responder("sin-partida", "u1", "a"))

    def test_formas_de_responder(self):
        opciones = ["Te ataca", "Huye", "El creeper", "Con huesos"]
        casos = {
            "a": 0, "A": 0, "a)": 0, "A.": 0, "(b)": 1, "c:": 2, "opción d": 3, "Opcion D": 3,
            "a) te ataca": 0, "te ataca": 0, "TE ATACA": 0, "Te ataca!!": 0,
            "huye": 1, "creeper": 2, "el creeper": 2, "huesos": 3, "con huesos": 3,
        }
        for texto, esperado in casos.items():
            self.assertEqual(interpretar(texto, opciones), esperado, texto)

    def test_lo_que_no_es_respuesta_no_gasta_el_intento(self):
        opciones = ["Te ataca", "Huye", "El creeper", "Con huesos"]
        for texto in ["a ver", "jajaja", "el", "", None, "abc", "creo que la a"]:
            self.assertIsNone(interpretar(texto, opciones), texto)

    def test_tildes_en_la_respuesta(self):
        self.assertEqual(interpretar("campos de champinones", ["En los campos de champiñones"]), 0)
        for texto in ("piedra base", "bedrock", "la piedra base (bedrock)", "Bedrock"):
            self.assertEqual(interpretar(texto, ["La piedra base (bedrock)"]), 0, texto)

    def test_terminar_por_tiempo(self):
        gestor = GestorTrivia()
        partida = gestor.empezar("c")
        self.assertTrue(gestor.terminar("c", partida))
        self.assertFalse(gestor.terminar("c", partida))

    def test_las_preguntas_estan_bien_hechas(self):
        for pregunta, correcta, incorrectas in PREGUNTAS:
            self.assertEqual(len(incorrectas), 3, pregunta)
            self.assertNotIn(correcta, incorrectas, pregunta)

    def test_comando_trivia(self):
        gestor = GestorTrivia()
        respuesta = responder("!trivia", trivia=gestor, chat_id="c")
        self.assertIn(gestor.activa("c").pregunta, respuesta)
        self.assertEqual(responder("!trivia", trivia=gestor, chat_id="c"), textos.TRIVIA_EN_MARCHA)

    def test_aciertos_en_la_base_de_datos_y_el_perfil(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-steve", "Steve")
        self.assertEqual(db.sumar_acierto_trivia("123", "uid-steve", "Steve"), 1)
        self.assertEqual(db.sumar_acierto_trivia("123", "uid-steve", "Steve"), 2)
        self.assertIn("ᴀᴄɪᴇʀᴛᴏꜱ ᴇɴ ʟᴀ ᴛʀɪᴠɪᴀ — 2", top("!perfil", db=db))


if __name__ == "__main__":
    unittest.main()
