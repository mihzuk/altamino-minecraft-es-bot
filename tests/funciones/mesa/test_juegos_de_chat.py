"""Pruebas: JuegosDeChat."""

import unittest

from bot import textos
from bot.funciones.eventos.encuestas import GestorEncuestas
from bot.funciones.juegos.trivia import PREGUNTAS, GestorTrivia
from tests.ayudantes import (
    responder,
    tearDownModule,  # noqa: F401
)


class TestJuegosDeChat(unittest.TestCase):
    def test_trivia_por_categorias(self):
        from bot.funciones.juegos.trivia import CATEGORIAS
        self.assertGreaterEqual(len(PREGUNTAS), 100)
        for categoria in ("mobs", "bloques", "mundo", "redstone", "crafteo", "historia"):
            self.assertIn(categoria, CATEGORIAS)
        trivia = GestorTrivia()
        texto = responder("!trivia redstone", trivia=trivia, chat_id="c")
        preguntas_redstone = {p for p, _, _ in CATEGORIAS["redstone"]}
        self.assertIn(trivia.activa("c").pregunta, preguntas_redstone)
        self.assertIn(trivia.activa("c").pregunta, texto)
        self.assertTrue(responder("!trivia pociones", trivia=GestorTrivia(), chat_id="d").startswith("No conozco"))

    def test_que_prefieres(self):
        from bot import datos
        encuestas = GestorEncuestas()
        texto = responder("!queprefieres", encuestas=encuestas, chat_id="c")
        encuesta = encuestas.activa("c")
        self.assertEqual(len(encuesta.opciones), 2)
        self.assertIn(encuesta.opciones[0], texto)
        self.assertTrue(all(len(d) == 2 for d in datos.cargar("dilemas")["dilemas"]))

    def test_palabra_encadenada(self):
        from bot.funciones.juegos import comandos as cmd_juegos
        from bot.funciones.mesa.partidas.encadenada import GestorEncadenada
        gestor = GestorEncadenada()
        responder("!encadenada", encadenadas=gestor, chat_id="c")
        activa = gestor.activa("c")
        letra = activa.letra
        #una palabra que no empieza por la letra no cuenta (es un mensaje normal)
        otra = "z" if letra != "z" else "y"
        self.assertIsNone(cmd_juegos.jugar_encadenada(gestor, "c", "uid-1", "Alex", otra + "orro"))
        respuesta = cmd_juegos.jugar_encadenada(gestor, "c", "uid-1", "Alex", letra + "aaaas")
        self.assertIn("Alex", respuesta)
        #el mismo no puede jugar dos veces seguidas
        self.assertEqual(cmd_juegos.jugar_encadenada(gestor, "c", "uid-1", "Alex", "saco"), textos.ENCADENADA_MISMO)
        self.assertIn("Steve", cmd_juegos.jugar_encadenada(gestor, "c", "uid-2", "Steve", "Sombrero"))
        #repetida no vale
        activa.palabra = "trass"
        activa.ultimo_id = "uid-2"
        self.assertEqual(cmd_juegos.jugar_encadenada(gestor, "c", "uid-1", "Alex", "sombrero"),
                         textos.ENCADENADA_REPETIDA)
        #al acabar el tiempo gana el último que acertó
        activa.ultima -= 61
        [(chat, terminada)] = gestor.caducadas()
        self.assertIn("gana Steve", cmd_juegos.fin_encadenada(terminada))


if __name__ == "__main__":
    unittest.main()
