"""Pruebas de los clanes: crear, invitar, donar, salir, la clasificación y el premio de temporada."""

import asyncio
import unittest
import unittest.mock as mock
from datetime import date

from bot import comandos, textos
from bot.funciones.clanes import clanes
from bot.funciones.temporada import temporada
from bot.nucleo.db import BaseDeDatos


class Base(unittest.TestCase):
    def setUp(self):
        self.ahora = [1_000_000]
        self.db = BaseDeDatos(reloj=lambda: self.ahora[0])
        self.addCleanup(self.db.cerrar)
        parche = mock.patch("bot.nucleo.tiempo.hoy", lambda: date(2026, 12, 10))
        parche.start()
        self.addCleanup(parche.stop)
        for user, nick in (("uid-steve", "Steve"), ("uid-alex", "Alex"), ("uid-bob", "Bob")):
            self.db.registrar_mensaje("123", user, nick)
            self.db.pagar_esmeraldas("123", user, nick, 5000)

    def c(self, texto, autor="uid-steve", nick="Steve", menciones=()):
        ctx = comandos.Contexto(args=[], autor_id=autor, autor_nick=nick, com_id="123", db=self.db,
                                menciones=list(menciones))
        respuesta = comandos.responder(texto, ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def con_clan(self):
        self.c("!clan crear Los Creepers")
        self.c("!clan invitar @Alex", menciones=["uid-alex"])
        self.c("!aceptar", autor="uid-alex", nick="Alex")
        return clanes.de(self.db, "123", "uid-steve")


class TestCrear(Base):
    def test_crear(self):
        self.assertTrue(self.c("!clan").startswith("No tienes clan"))
        self.assertEqual(self.c("!clan crear Yo"), textos.CLAN_NO_CREADO["nombre"].format(minimo=3, maximo=20))
        self.assertTrue(self.c("!clan crear  Los   Creepers ").startswith("¡Nace el clan Los Creepers!"))
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), 5000 - clanes.PRECIO)
        self.assertEqual(self.c("!clan crear Otro"), textos.CLAN_NO_CREADO["ya_tiene"])
        self.assertEqual(self.c("!clan crear los creepers", autor="uid-alex", nick="Alex"),
                         textos.CLAN_NO_CREADO["repetido"].format(nombre="los creepers"))
        self.assertIn("nivel 1 · jefe: Steve", self.c("!clan"))

    def test_sin_dinero(self):
        self.db.cobrar_esmeraldas("123", "uid-bob", 4500)
        self.assertEqual(self.c("!clan crear Los Pobres", autor="uid-bob", nick="Bob"),
                         textos.CLAN_NO_CREADO["pobre"].format(precio="1.000", tienes="500"))


class TestMiembros(Base):
    def test_invitar_y_aceptar(self):
        self.c("!clan crear Los Creepers")
        self.assertEqual(self.c("!clan invitar @Steve", autor="uid-alex", nick="Alex", menciones=["uid-steve"]),
                         textos.CLAN_SOLO_JEFE)
        invitacion = self.c("!clan invitar @Alex", menciones=["uid-alex"])
        self.assertEqual(invitacion.menciones, ["uid-alex"])
        bienvenida = self.c("!aceptar", autor="uid-alex", nick="Alex")
        self.assertIn("se une al clan Los Creepers", bienvenida.texto)
        self.assertEqual(clanes.de(self.db, "123", "uid-alex").nombre, "Los Creepers")
        self.assertIn("Los Creepers (nivel 1)", self.c("!perfil", autor="uid-alex", nick="Alex"))

    def test_rechazar_y_caducar(self):
        self.c("!clan crear Los Creepers")
        self.c("!clan invitar @Alex", menciones=["uid-alex"])
        self.assertIn("no quiere unirse", self.c("!rechazar", autor="uid-alex", nick="Alex"))
        self.c("!clan invitar @Alex", menciones=["uid-alex"])
        self.ahora[0] += clanes.DURACION_INVITACION + 1
        self.assertEqual(self.c("!aceptar", autor="uid-alex", nick="Alex"), textos.NADA_PENDIENTE)
        self.assertIsNone(clanes.de(self.db, "123", "uid-alex"))

    def test_plazas_segun_el_nivel(self):
        clan = self.con_clan()
        self.assertEqual(clan.plazas, clanes.PLAZAS_BASE + 1)
        for i in range(clan.plazas - 2):
            clanes.unirse(self.db, clan, f"uid-{i}", None)
        self.assertEqual(self.c("!clan invitar @Bob", menciones=["uid-bob"]), textos.CLAN_LLENO.format(plazas=clan.plazas))
        subida = self.c("!clan donar 2000")
        self.assertIn("sube a nivel 2", subida)
        self.assertIsInstance(self.c("!clan invitar @Bob", menciones=["uid-bob"]), comandos.Respuesta)

    def test_salir_pasa_el_mando_y_disuelve(self):
        self.con_clan()
        self.c("!clan donar 100", autor="uid-alex", nick="Alex")
        self.assertEqual(self.c("!clan salir"), textos.CLAN_NUEVO_JEFE.format(clan="Los Creepers", jefe="Alex"))
        self.assertEqual(clanes.de(self.db, "123", "uid-alex").lider_id, "uid-alex")
        self.assertEqual(self.c("!clan salir", autor="uid-alex", nick="Alex"),
                         textos.CLAN_DISUELTO.format(clan="Los Creepers"))
        self.assertIsNone(clanes.buscar(self.db, "123", "Los Creepers"))

    def test_expulsar(self):
        self.con_clan()
        self.assertEqual(self.c("!clan expulsar @Steve", menciones=["uid-steve"]), textos.CLAN_NO_ES_DEL_CLAN)
        self.assertIn("ya no es del clan", self.c("!clan expulsar @Alex", menciones=["uid-alex"]))
        self.assertIsNone(clanes.de(self.db, "123", "uid-alex"))

    def test_el_banco_no_se_saca(self):
        clan = self.con_clan()
        self.c("!clan donar 300")
        self.assertEqual(clanes.obtener(self.db, clan.id).banco, 300)
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), 5000 - clanes.PRECIO - 300)
        self.assertEqual(self.c("!clan donar 99999"), textos.DAR_NO_TIENES.format(cosa="esmeraldas"))


class TestCompeticion(Base):
    def test_clasificacion_y_premio(self):
        self.con_clan()
        self.c("!clan crear Los Zombis", autor="uid-bob", nick="Bob")
        temporada.sumar(self.db, "123", "uid-steve", "Steve", "jefe")
        temporada.sumar(self.db, "123", "uid-alex", "Alex", "jefe")
        temporada.sumar(self.db, "123", "uid-bob", "Bob", "reto")
        texto = self.c("!clanes")
        self.assertLess(texto.index("Los Zombis"), texto.index("Los Creepers"))
        ganador, miembros = clanes.premiar_temporada(self.db, "123", "2026-12")
        self.assertEqual(ganador.nombre, "Los Zombis")
        self.assertEqual(self.db.esmeraldas("123", "uid-bob"), 5000 - clanes.PRECIO + clanes.PREMIO_MEJOR)
        #una sola vez por temporada
        self.assertIsNone(clanes.premiar_temporada(self.db, "123", "2026-12"))
        anuncio = comandos.clanes.anuncio_ganador(ganador, miembros, "2026-12")
        self.assertEqual(anuncio.menciones, ["uid-bob"])

    def test_sin_puntos_no_hay_ganador(self):
        self.con_clan()
        self.assertIsNone(clanes.premiar_temporada(self.db, "123", "2026-12"))


if __name__ == "__main__":
    unittest.main()
