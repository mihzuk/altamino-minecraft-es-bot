"""Pruebas: Agenda."""

import time
import unittest

from bot import comandos, textos
from bot.dibujo import estilo
from bot.nucleo import tiempo
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class TestAgenda(unittest.TestCase):
    def setUp(self):
        tiempo.usar_zona("America/Bogota")
        #el reloj de la base de datos empieza en la hora real (las fechas de !evento son reales)
        #y se puede mover para probar los avisos
        self.ahora = [int(time.time())]
        self.db = nueva_db(reloj=lambda: self.ahora[0])

    def e(self, texto, autor="uid-1", nick="Alex", staff=False, chat="c"):
        return responder(texto, db=self.db, autor_id=autor, autor_nick=nick, es_staff=staff, chat_id=chat)

    def test_leer_cuando(self):
        from datetime import datetime

        from bot.funciones.eventos import agenda
        from bot.nucleo.tiempo import _zona as zona
        ahora = datetime(2026, 11, 29, 12, 0, tzinfo=zona)
        cuando = agenda.leer_cuando("5/12", "18:00", ahora)
        self.assertEqual((cuando.day, cuando.month, cuando.year, cuando.hour), (5, 12, 2026, 18))
        #una fecha que ya pasó este año es la del año que viene
        self.assertEqual(agenda.leer_cuando("1/1", "10:00", ahora).year, 2027)
        for fecha, hora in [("31/2", "10:00"), ("5/12", "25:00"), ("ayer", "10:00"), ("1/1/2020", "10:00")]:
            self.assertIsNone(agenda.leer_cuando(fecha, hora, ahora), (fecha, hora))

    def test_niveles_de_aviso(self):
        from bot.funciones.eventos import agenda
        self.assertEqual(agenda.nivel_de_aviso(100_000, 0), 0)
        self.assertEqual(agenda.nivel_de_aviso(86_400, 0), agenda.AVISO_DIA)
        self.assertEqual(agenda.nivel_de_aviso(3_000, 0), agenda.AVISO_HORA)
        self.assertEqual(agenda.nivel_de_aviso(0, 0), agenda.AVISO_EMPIEZA)

    def test_crear_apuntarse_y_avisos(self):
        from bot.funciones.eventos import agenda
        cuando = self.ahora[0] + 3 * 86400
        evento = agenda.crear(self.db, "123", "c", "Torneo", cuando, "uid-staff")
        self.assertTrue(self.e("!voy").startswith("¡Apuntado/a a Torneo!"))
        self.assertEqual(self.e("!voy"), textos.VOY_YA.format(titulo="Torneo"))
        self.e("!voy 1", autor="uid-2", nick="Steve")
        self.assertEqual(len(agenda.asistentes(self.db, evento.id)), 2)
        self.assertEqual(agenda.avisos_pendientes(self.db), [])
        #un día antes
        self.ahora[0] = cuando - 86400 + 5
        [(avisado, nivel)] = agenda.avisos_pendientes(self.db)
        self.assertEqual((avisado.id, nivel), (evento.id, agenda.AVISO_DIA))
        respuesta = comandos.aviso_evento(self.db, avisado, nivel)
        self.assertEqual(respuesta.menciones, ["uid-1", "uid-2"])
        self.assertIn(estilo.mencion("Steve"), respuesta.texto)
        #no se repite
        self.assertEqual(agenda.avisos_pendientes(self.db), [])
        #si el bot estuvo apagado hasta que empezó, solo va el aviso de empezar
        self.ahora[0] = cuando + 60
        self.assertEqual([n for _, n in agenda.avisos_pendientes(self.db)], [agenda.AVISO_EMPIEZA])

    def test_un_evento_muy_cercano_no_avisa_de_lo_que_ya_paso(self):
        from bot.funciones.eventos import agenda
        agenda.crear(self.db, "123", "c", "Ya casi", self.ahora[0] + 1800, "uid-staff")
        self.assertEqual(agenda.avisos_pendientes(self.db), [])

    def test_comandos_de_staff_y_cancelar(self):
        self.assertEqual(self.e("!evento 5/12 18:00 Torneo"), textos.SOLO_STAFF)
        self.assertIn("Torneo de construcción", self.e("!evento 5/12 18:00 Torneo de construcción", staff=True))
        self.assertEqual(self.e("!evento mañana Torneo", staff=True), textos.EVENTO_FORMATO)
        self.assertIn("Torneo de construcción", self.e("!eventos"))
        self.e("!voy 1")
        cancelado = self.e("!evento borrar 1", staff=True)
        self.assertEqual(cancelado.menciones, ["uid-1"])
        self.assertEqual(self.e("!eventos"), textos.EVENTOS_VACIO)
        self.assertEqual(self.e("!voy 1"), textos.VOY_CUAL)

    def test_novoy(self):
        from bot.funciones.eventos import agenda
        agenda.crear(self.db, "123", "c", "Torneo", self.ahora[0] + 86400 * 2, "uid-staff")
        self.assertEqual(self.e("!novoy"), textos.NOVOY_NO.format(titulo="Torneo"))
        self.e("!voy")
        self.assertEqual(self.e("!novoy"), textos.NOVOY_OK.format(titulo="Torneo"))


if __name__ == "__main__":
    unittest.main()
