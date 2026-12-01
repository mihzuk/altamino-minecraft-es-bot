"""Pruebas: Retos."""

import asyncio
import unittest

from bot import comandos, textos
from tests.ayudantes import (
    contexto,
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestRetos(unittest.TestCase):
    def setUp(self):
        from bot.funciones.mesa.partidas import GestorPartidas
        from bot.funciones.mesa.partidas.ahorcado import GestorAhorcado
        self.db = nueva_db()
        self.partidas = GestorPartidas()
        self.ahorcados = GestorAhorcado()
        for uid, nick in (("uid-1", "Alex"), ("uid-2", "Steve")):
            self.db.registrar_mensaje("123", uid, nick)
            self.db.pagar_esmeraldas("123", uid, nick, 100)

    def m(self, texto, autor="uid-1", nick="Alex", menciones=()):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, chat_id="c", bot_id="uid-bot",
                       menciones=list(menciones), partidas=self.partidas, ahorcados=self.ahorcados)
        respuesta = comandos.responder(texto, ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def mover(self, autor, texto):
        from bot.funciones.mesa import comandos as mesa
        return mesa.jugar_mensaje(self.db, self.partidas, "123", "c", autor, texto)

    def test_reto_con_apuesta_y_victoria(self):
        reto = self.m("!reto 3raya @Steve 40", menciones=["uid-2"])
        self.assertEqual(reto.menciones, ["uid-2"])
        #solo el retado puede aceptar
        self.assertEqual(self.m("!acepto"), textos.SIN_RETO)
        turno = self.m("!acepto", autor="uid-2", nick="Steve")
        self.assertEqual(turno.menciones, ["uid-1"])
        #se cobra la apuesta a los dos al empezar
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 60)
        self.assertEqual(self.db.esmeraldas("123", "uid-2"), 60)
        for autor, casilla in [("uid-1", "1"), ("uid-2", "4"), ("uid-1", "2"), ("uid-2", "5")]:
            self.mover(autor, casilla)
        final = self.mover("uid-1", "3")
        self.assertIn("Gana Alex", final)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 140)
        self.assertEqual(self.db.esmeraldas("123", "uid-2"), 60)
        self.assertIsNone(self.partidas.partida("c"))

    def test_rendirse_y_casos_que_no_valen(self):
        self.assertEqual(self.m("!reto parchis @Steve", menciones=["uid-2"]), textos.RETO_JUEGO_NO)
        self.assertEqual(self.m("!reto 3raya @Alex", menciones=["uid-1"]), textos.RETO_A_TI_MISMO)
        self.assertEqual(self.m("!reto 3raya @Steve 500", menciones=["uid-2"]),
                         textos.RETO_SIN_FONDOS.format(apuesta=500))
        self.m("!reto conecta4 @Steve 10", menciones=["uid-2"])
        self.assertEqual(self.m("!reto 3raya @Steve", menciones=["uid-2"]), textos.RETO_OCUPADO)
        self.m("!acepto", autor="uid-2", nick="Steve")
        self.assertIn("Steve se rinde", self.m("!rendirse", autor="uid-2", nick="Steve"))
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 110)

    def test_rechazo(self):
        self.m("!reto 3raya @Steve", menciones=["uid-2"])
        self.assertEqual(self.m("!rechazo", autor="uid-2", nick="Steve"), textos.RETO_RECHAZADO)
        self.assertFalse(self.partidas.ocupado("c"))

    def test_ahorcado(self):
        from bot.funciones.mesa import comandos as mesa
        self.m("!ahorcado")
        activa = self.ahorcados.activa("c")
        letra = next(c for c in activa.palabra if c.isalpha())
        self.assertIn("¡Bien!", mesa.letra_ahorcado(self.ahorcados, "c", "Alex", letra.upper()))
        self.assertIn("ya se probó", mesa.letra_ahorcado(self.ahorcados, "c", "Alex", letra))
        #un mensaje normal no cuenta
        self.assertIsNone(mesa.letra_ahorcado(self.ahorcados, "c", "Alex", "hola"))
        self.assertIn("lo ha resuelto", self.m(f"!resolver {activa.palabra}", autor="uid-2", nick="Steve"))
        self.assertIsNone(self.ahorcados.activa("c"))

    def test_ahorcado_sin_vidas(self):
        self.m("!ahorcado")
        activa = self.ahorcados.activa("c")
        for _ in range(6):
            texto = self.m("!resolver nadadenada")
        self.assertIn("Sin vidas", texto)
        self.assertIn(activa.palabra.upper(), texto)

    def test_palabras_del_ahorcado(self):
        from bot import datos
        palabras = datos.cargar("palabras")["ahorcado"]
        self.assertEqual(len(palabras), len(set(palabras)))
        self.assertTrue(all(p.isalpha() and p == p.lower() for p in palabras))


if __name__ == "__main__":
    unittest.main()
