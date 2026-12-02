"""Pruebas de las temporadas: puntos, pase, podio y cierre del mes."""

import random
import unittest
import unittest.mock as mock
from datetime import date

from bot import comandos, textos
from bot.funciones.coleccion import coleccion
from bot.funciones.comunidad import logros
from bot.funciones.gatito import gatito
from bot.funciones.granja import granja
from bot.funciones.perfil import apariencia
from bot.funciones.temporada import temporada
from bot.nucleo.db import BaseDeDatos


def en(dia: date):
    return mock.patch("bot.nucleo.tiempo.hoy", lambda: dia)


DICIEMBRE = date(2026, 12, 10)
ENERO = date(2027, 1, 2)


class Base(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)
        parche = en(DICIEMBRE)
        parche.start()
        self.addCleanup(parche.stop)

    def c(self, texto, autor="uid-steve", nick="Steve"):
        ctx = comandos.Contexto(args=[], autor_id=autor, autor_nick=nick, com_id="123", db=self.db)
        return comandos.responder(texto, ctx)


class TestPuntos(Base):
    def test_temporada_actual(self):
        self.assertEqual(temporada.actual(), "2026-12")
        self.assertEqual(temporada.nombre("2026-12"), "diciembre de 2026")
        self.assertEqual(temporada.dias_que_quedan(), 22)

    def test_se_ganan_jugando(self):
        coleccion.guardar(self.db, "123", "uid-steve", coleccion.catalogo()["zombi"], False)
        #un repetido no da puntos
        coleccion.guardar(self.db, "123", "uid-steve", coleccion.catalogo()["zombi"], False)
        gatito.cuidar(self.db, "123", "uid-steve", "Steve", "jugar")
        self.assertEqual(temporada.puntos(self.db, "123", "uid-steve"),
                         temporada.PUNTOS["mob_nuevo"] + temporada.PUNTOS["gatito"])

    def test_cosechas(self):
        reloj = [0]
        db = BaseDeDatos(reloj=lambda: reloj[0])
        self.addCleanup(db.cerrar)
        db.pagar_esmeraldas("123", "uid-steve", "Steve", 100)
        granja.plantar(db, "123", "uid-steve", "trigo")
        granja.plantar(db, "123", "uid-steve", "trigo")
        reloj[0] += 3 * 3600
        granja.cosechar(db, "123", "uid-steve", random.Random(1))
        self.assertEqual(temporada.puntos(db, "123", "uid-steve"), 2 * temporada.PUNTOS["cosecha"])

    def test_cada_mes_empieza_de_cero(self):
        temporada.sumar(self.db, "123", "uid-steve", "Steve", "jefe")
        with en(ENERO):
            self.assertEqual(temporada.puntos(self.db, "123", "uid-steve"), 0)
        self.assertEqual(temporada.puntos(self.db, "123", "uid-steve"), 20)


class TestPase(Base):
    def test_se_cobra_una_vez_por_nivel(self):
        temporada.sumar(self.db, "123", "uid-steve", "Steve", "jefe", veces=5)
        cobros = temporada.cobrar_pase(self.db, "123", "uid-steve", "Steve")
        self.assertEqual([c.nivel.puntos for c in cobros], [100])
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), 200)
        self.assertEqual(temporada.cobrar_pase(self.db, "123", "uid-steve", "Steve"), [])
        #de golpe a lo más alto: cobra los dos que faltan, y el fondo exclusivo
        temporada.sumar(self.db, "123", "uid-steve", "Steve", "reto", veces=10)
        cobros = temporada.cobrar_pase(self.db, "123", "uid-steve", "Steve")
        self.assertEqual([c.nivel.puntos for c in cobros], [300, 600])
        self.assertEqual(cobros[1].articulo, "fondo_aurora")
        self.assertTrue(apariencia.tiene(self.db, "123", "uid-steve", "fondo_aurora"))
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), 700)

    def test_si_ya_tiene_el_fondo_le_dan_esmeraldas(self):
        temporada.sumar(self.db, "123", "uid-steve", "Steve", "reto", veces=12)
        temporada.cobrar_pase(self.db, "123", "uid-steve", "Steve")
        with en(ENERO):
            temporada.sumar(self.db, "123", "uid-steve", "Steve", "reto", veces=12)
            ultimo = temporada.cobrar_pase(self.db, "123", "uid-steve", "Steve")[-1]
        self.assertIsNone(ultimo.articulo)
        self.assertEqual(ultimo.esmeraldas, 1000)

    def test_mensaje(self):
        temporada.sumar(self.db, "123", "uid-steve", "Steve", "jefe", veces=5)
        mensajes = comandos.temporada.cobros("Steve", temporada.cobrar_pase(self.db, "123", "uid-steve", "Steve"))
        self.assertEqual(len(mensajes), 1)
        self.assertIn("200 esmeraldas", mensajes[0])


class TestCierre(Base):
    def test_podio_al_empezar_el_mes(self):
        for user, veces in (("uid-a", 5), ("uid-b", 3), ("uid-c", 1), ("uid-d", 9)):
            temporada.sumar(self.db, "123", user, user.upper(), "jefe", veces=veces)
        #en el mismo mes no se cierra
        self.assertEqual(temporada.cerrar_pendientes(self.db), [])
        with en(ENERO):
            cierre, = temporada.cerrar_pendientes(self.db)
            self.assertEqual(temporada.cerrar_pendientes(self.db), [])
        self.assertEqual([u for u, _, _, _ in cierre.podio], ["uid-d", "uid-a", "uid-b"])
        self.assertEqual(self.db.esmeraldas("123", "uid-d"), temporada.PODIO[0])
        self.assertEqual(self.db.esmeraldas("123", "uid-c"), 0)
        self.assertIn("campeon", [lg.clave for lg in logros.revisar(self.db, "123", "uid-b")])
        anuncio = comandos.temporada.anuncio_cierre(cierre)
        self.assertEqual(anuncio.menciones, ["uid-d", "uid-a", "uid-b"])
        self.assertIn("diciembre de 2026", anuncio.texto)


class TestComando(Base):
    def test_temporada(self):
        texto = self.c("!temporada")
        #el título va en versalitas
        self.assertIn("[CI]quedan 22 días", texto)
        self.assertIn("Te faltan 100 puntos para 200 esmeraldas", texto)
        self.assertIn("Nadie tiene puntos aún", texto)
        temporada.sumar(self.db, "123", "uid-steve", "Steve", "jefe")
        texto = self.c("!temporada")
        self.assertIn("🥇 Steve — 20", texto)
        self.assertIn("Te faltan 80 puntos", texto)

    def test_el_pase_completo(self):
        temporada.sumar(self.db, "123", "uid-steve", "Steve", "reto", veces=13)
        self.assertIn(textos.PASE_COMPLETO, self.c("!temporada"))


if __name__ == "__main__":
    unittest.main()
