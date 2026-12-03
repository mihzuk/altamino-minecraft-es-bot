"""Pruebas de !chat: lo que se apaga o se permite solo en un chat."""

import unittest

from bot import comandos, textos
from bot.funciones.staff import apagados
from bot.nucleo.ajustes import AJUSTES, Ajustes
from tests.ayudantes import contexto, nueva_db, tearDownModule  # noqa: F401


class TestChat(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()

    def c(self, texto, chat="chat-juegos", staff=True):
        ctx = contexto(db=self.db, es_staff=staff, chat_id=chat,
                       apagados_chat=apagados.del_chat(self.db, "123", chat))
        return comandos.responder(texto, ctx)

    def test_solo_el_staff(self):
        self.assertEqual(self.c("!chat apagar casino", staff=False), textos.SOLO_STAFF)

    def test_apagar_y_encender_solo_en_un_chat(self):
        self.assertEqual(self.c("!chat apagar casino"), textos.CHAT_APAGADO.format(nombre="casino"))
        self.assertEqual(self.c("!rueda"), textos.APAGADO_CHAT)
        #en los demás chats sigue igual
        self.assertNotEqual(self.c("!rueda", chat="chat-general"), textos.APAGADO_CHAT)
        self.assertIn("casino", self.c("!chat"))
        self.assertEqual(self.c("!chat encender casino"), textos.CHAT_ENCENDIDO.format(nombre="casino"))
        self.assertNotEqual(self.c("!rueda"), textos.APAGADO_CHAT)
        self.assertEqual(self.c("!chat apagar config"), textos.COMANDOS_NO_SE_PUEDE.format(nombre="config"))

    def test_solo_unas_secciones(self):
        self.assertEqual(self.c("!chat solo juegos"), textos.CHAT_SOLO_OK.format(secciones="juegos"))
        self.assertNotEqual(self.c("!dado"), textos.APAGADO_CHAT)
        self.assertEqual(self.c("!rueda"), textos.APAGADO_CHAT)
        self.assertEqual(self.c("!cumple"), textos.APAGADO_CHAT)
        #el staff, !ayuda y lo que no es de una sección siguen
        self.assertNotEqual(self.c("!ayuda"), textos.APAGADO_CHAT)
        self.assertIn("Solo: juegos", self.c("!chat"))
        self.assertTrue(self.c("!chat solo nada").startswith("No conozco nada"))
        self.assertTrue(self.c("!chat solo").startswith("Así:"))
        self.assertEqual(self.c("!chat todo"), textos.CHAT_TODO)
        self.assertNotEqual(self.c("!rueda"), textos.APAGADO_CHAT)
        self.assertIn("lo mismo que el resto", self.c("!chat"))

    def test_un_comando_en_dos_secciones_sigue_si_una_esta_permitida(self):
        #!votar está en juegos (queprefieres) y en eventos (encuestas)
        dos = [n for n in apagados.comandos_de("juegos") if n in apagados.comandos_de("eventos")]
        apagados.limitar_chat(self.db, "123", "chat-juegos", ["juegos"])
        for nombre in dos:
            self.assertNotIn(nombre, apagados.del_chat(self.db, "123", "chat-juegos"))


class TestInvitaciones(unittest.TestCase):
    def test_ajuste_de_opciones(self):
        db = nueva_db()
        ajustes = Ajustes(db)
        self.assertEqual(ajustes.valor("invitaciones"), "todos")
        self.assertEqual(ajustes.poner("invitaciones", "STAFF"), "staff")
        self.assertIsNone(ajustes.poner("invitaciones", "quizás"))
        respuesta = comandos.responder("!config invitaciones quizás", contexto(db=db, es_staff=True, ajustes=ajustes))
        self.assertIn("todos o staff o nadie", respuesta)
        self.assertEqual(AJUSTES["invitaciones"].opciones, ("todos", "staff", "nadie"))
