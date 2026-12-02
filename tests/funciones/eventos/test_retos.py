"""Pruebas del reto semanal de construcción (!desafio) y del dato curioso (!dato)."""

import asyncio
import random
import unittest
import unittest.mock as mock
from datetime import date, datetime

from bot import comandos, textos
from bot.funciones.economia import reglas_economia
from bot.funciones.eventos import curiosidades, retos
from bot.nucleo.db import BaseDeDatos

#el lunes 30/11/2026 es la semana 2026-W49
LUNES = datetime(2026, 11, 30, 11, 0)
MIERCOLES = datetime(2026, 12, 2, 18, 0)
SABADO = datetime(2026, 12, 5, 12, 0)
LUNES_SIGUIENTE = datetime(2026, 12, 7, 10, 30)


class TestDesafio(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)
        self.cuando(MIERCOLES)

    def cuando(self, momento: datetime) -> None:
        parche = mock.patch("bot.nucleo.tiempo.ahora", lambda: momento)
        parche.start()
        self.addCleanup(parche.stop)

    def responder(self, texto, autor="uid-steve", nick="Steve", staff=False):
        ctx = comandos.Contexto(args=[], autor_id=autor, autor_nick=nick, com_id="123", db=self.db,
                                es_staff=staff, chat_id="chat-retos")
        return comandos.responder(texto, ctx)

    def test_sin_chat(self):
        self.assertEqual(self.responder("!desafio"), textos.RETO_SIN_CHAT)
        self.assertEqual(self.responder("!entregar https://a.com"), textos.RETO_SIN_CHAT)
        self.assertEqual(self.responder("!desafio aquí"), textos.SOLO_STAFF)

    def test_el_staff_lo_empieza(self):
        texto = self.responder("!desafio aquí", staff=True)
        self.assertIn(textos.RETO_AQUI, texto)
        reto = retos.actual(self.db, "123")
        self.assertIn(reto.tema, retos.temas())
        self.assertIn(reto.tema, self.responder("!desafio"))
        self.assertEqual(self.responder("!desafio tema Un castillo de hielo", staff=True),
                         textos.RETO_TEMA_OK.format(tema="Un castillo de hielo"))
        self.assertEqual(retos.actual(self.db, "123").tema, "Un castillo de hielo")
        self.assertEqual(self.responder("!desafio no", staff=True), textos.RETO_QUITADO)
        self.assertEqual(self.responder("!desafio"), textos.RETO_SIN_CHAT)

    def test_el_reto_de_mesa_sigue_existiendo(self):
        #!reto es para retar a alguien a un juego de mesa: no se debe confundir
        respuesta = self.responder("!reto")
        if hasattr(respuesta, "__await__"):
            respuesta = asyncio.run(respuesta)
        self.assertNotEqual(respuesta, textos.RETO_SIN_CHAT)

    def test_entregar_y_votar(self):
        self.responder("!desafio aquí", staff=True)
        self.assertEqual(self.responder("!entregar"), textos.RETO_ENTREGAR_FORMATO)
        self.assertEqual(self.responder("!entregar hola"), textos.RETO_ENTREGAR_FORMATO)
        self.assertEqual(self.responder("!entregas"), textos.RETO_SIN_ENTREGAS)
        self.assertEqual(self.responder("!entregar http://aminoapps.com/p/1"),
                         textos.RETO_ENTREGA_NUEVA.format(nombre=textos.nombre("Steve"), numero=1))
        self.assertEqual(self.responder("!entregar http://aminoapps.com/p/2"),
                         textos.RETO_ENTREGA_CAMBIADA.format(nombre=textos.nombre("Steve")))
        self.responder("!entregar http://aminoapps.com/p/3", autor="uid-alex", nick="Alex")
        entregas = self.responder("!entregas")
        self.assertIn("http://aminoapps.com/p/2", entregas)
        self.assertNotIn("votos", entregas)
        #entre semana aún no se vota
        self.assertEqual(self.responder("!votarreto 1", autor="uid-alex"), textos.RETO_VOTO_ANTES)

        self.cuando(SABADO)
        self.assertEqual(self.responder("!entregar http://x.com"), textos.RETO_ENTREGAS_CERRADAS)
        self.assertEqual(self.responder("!votarreto"), textos.RETO_VOTAR_FORMATO)
        self.assertEqual(self.responder("!votarreto 9"), textos.RETO_VOTO_NO_EXISTE)
        self.assertEqual(self.responder("!votarreto 1"), textos.RETO_VOTO_PROPIO)
        self.assertEqual(self.responder("!votarreto 1", autor="uid-alex"),
                         textos.RETO_VOTO_OK.format(nombre=textos.nombre("Steve")))
        self.responder("!votarreto 1", autor="uid-otro")
        #se puede cambiar el voto
        self.responder("!votarreto 2", autor="uid-otro")
        self.responder("!votarreto 1", autor="uid-otro")
        self.assertIn("2 votos", self.responder("!entregas"))

        #el lunes siguiente se cierra, se reparten premios y empieza otro
        self.cuando(LUNES_SIGUIENTE)
        anuncios = retos.toca(self.db, random.Random(1))
        self.assertEqual(len(anuncios), 1)
        resultados, nuevo = anuncios[0]
        self.assertEqual([g.user_id for g in resultados[0].ganadores], ["uid-steve"])
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), retos.PREMIO_GANADOR)
        self.assertEqual(self.db.esmeraldas("123", "uid-alex"), retos.PREMIO_PARTICIPAR)
        self.assertIn(retos.TITULO_GANADOR, self.db.compras("123", "uid-steve"))
        self.assertNotEqual(nuevo.semana, resultados[0].reto.semana)
        #no se repite el anuncio
        self.assertEqual(retos.toca(self.db), [])
        #y el anuncio menciona al ganador
        anuncio = comandos.actividades.anuncio_reto(resultados[0])
        self.assertEqual(anuncio.menciones, ["uid-steve"])
        self.assertIn(str(retos.PREMIO_GANADOR), anuncio.texto)

    def test_empate_y_sin_votos(self):
        self.responder("!desafio aquí", staff=True)
        self.responder("!entregar https://a.com/1")
        self.responder("!entregar https://a.com/2", autor="uid-alex", nick="Alex")
        self.cuando(SABADO)
        self.responder("!votarreto 2")
        self.responder("!votarreto 1", autor="uid-alex")
        reto = retos.actual(self.db, "123")
        resultado = retos.cerrar(self.db, reto)
        self.assertEqual(len(resultado.ganadores), 2)
        sin_votos = retos.Resultado(reto, resultado.entregas, [])
        self.assertIn("Nadie votó", comandos.actividades.anuncio_reto(sin_votos).texto)

    def test_el_lunes_espera_a_la_hora(self):
        retos.poner_chat(self.db, "123", "chat-retos")
        self.cuando(LUNES.replace(hour=8))
        self.assertEqual(retos.toca(self.db), [])
        self.assertEqual(self.responder("!desafio"), textos.RETO_ESPERA)
        self.cuando(LUNES)
        self.assertEqual(len(retos.toca(self.db)), 1)

    def test_no_repite_temas_recientes(self):
        retos.poner_chat(self.db, "123", "chat-retos")
        vistos = set()
        for semana in range(retos.SIN_REPETIR):
            self.cuando(datetime.fromisocalendar(2027, semana + 1, 3))
            vistos.add(retos.toca(self.db, random.Random(semana))[0][1].tema)
        self.assertEqual(len(vistos), retos.SIN_REPETIR)

    def test_el_titulo_no_se_vende(self):
        self.assertNotIn("Arquitecto", self.responder("!tienda"))
        self.assertEqual(self.responder("!comprar arquitecto"),
                         textos.COMPRAR_EXCLUSIVO.format(nombre="Arquitecto de la semana", como=reglas_economia.RETO))
        self.db.ejecutar("INSERT INTO compras (com_id, user_id, articulo) VALUES ('123', 'uid-steve', 'arquitecto')")
        self.assertIn("Arquitecto", self.responder("!tienda"))
        self.assertIn("Arquitecto de la semana", self.responder("!titulo arquitecto"))


class TestDato(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)

    def test_dato_al_azar(self):
        ctx = comandos.Contexto(args=[], autor_id="uid", autor_nick="Steve", com_id="123", db=self.db)
        texto = comandos.responder("!dato", ctx)
        self.assertTrue(any(c in texto for c in curiosidades.todas()))

    def test_todos_salen_antes_de_repetir(self):
        inicio = date(2026, 1, 1).toordinal()
        n = len(curiosidades.todas())
        dias = {curiosidades.del_dia(date.fromordinal(inicio + i)) for i in range(n)}
        self.assertEqual(len(dias), n)

    def test_publica_una_vez_al_dia(self):
        curiosidades.poner_chat(self.db, "123", "chat-dato")
        with mock.patch("bot.nucleo.tiempo.ahora", lambda: datetime(2026, 12, 1, 9, 0)):
            self.assertEqual(curiosidades.toca_publicar(self.db), [])
        with mock.patch("bot.nucleo.tiempo.ahora", lambda: datetime(2026, 12, 1, 13, 0)):
            self.assertEqual(curiosidades.toca_publicar(self.db), [("123", "chat-dato")])
            self.assertEqual(curiosidades.toca_publicar(self.db), [])

    def test_aqui_solo_staff(self):
        ctx = comandos.Contexto(args=[], autor_id="uid", autor_nick="Steve", com_id="123", db=self.db,
                                chat_id="c")
        self.assertEqual(comandos.responder("!dato aquí", ctx), textos.SOLO_STAFF)
        ctx.es_staff = True
        self.assertEqual(comandos.responder("!dato aquí", ctx), textos.DATO_AQUI)
        self.assertEqual(curiosidades.chat(self.db, "123"), "c")


if __name__ == "__main__":
    unittest.main()
