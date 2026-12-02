"""Pruebas: UneteYSalir."""

import asyncio
import time
import unittest
import unittest.mock as mock
from types import SimpleNamespace

from bot import comandos, textos
from tests.ayudantes import (
    ClienteChatsFalso,
    contexto,
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestUneteYSalir(unittest.TestCase):
    def setUp(self):
        self.falso = ClienteChatsFalso()
        self.db = nueva_db()

    def u(self, texto, autor="uid-1", staff=False):
        ctx = contexto(self.db, autor_id=autor, autor_nick="Alex", chat_id="c", es_staff=staff, bot_id="uid-bot",
                       cliente=self.falso, sub_client=self.falso, enviar_a=self.falso.enviar_a)
        respuesta = comandos.responder(texto, ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def test_entra_en_un_chat_publico_y_saluda(self):
        self.assertEqual(self.u("!unete https://altamino/chat-publico"),
                         textos.UNETE_OK.format(titulo="Construcciones"))
        self.assertEqual(self.falso.entradas, ["chat-pub"])
        chat, saludo = self.falso.enviados[0]
        self.assertEqual(chat, "chat-pub")
        self.assertIn("Alex", saludo)

    def test_lo_que_no_vale(self):
        self.assertEqual(self.u("!unete"), textos.UNETE_FORMATO)
        self.assertEqual(self.u("!unete https://altamino/nada"), textos.UNETE_NO_ES_CHAT)
        self.assertEqual(self.u("!unete https://altamino/blog"), textos.UNETE_NO_ES_CHAT)
        self.assertEqual(self.u("!unete https://altamino/otra"), textos.UNETE_OTRA_COMUNIDAD)
        self.assertEqual(self.u("!unete https://altamino/chat-privado"), textos.UNETE_NO_PUBLICO)
        self.falso.mis_chats.append("chat-pub")
        self.assertEqual(self.u("!unete https://altamino/chat-publico"), textos.UNETE_YA_ESTOY)
        self.assertEqual(self.falso.entradas, [])

    def test_como_mucho_cien_chats(self):
        #los privados no cuentan
        self.falso.mis_chats = [{"threadId": f"p{i}", "type": 0} for i in range(150)]
        self.falso.mis_chats += [f"x{i}" for i in range(99)]
        self.assertEqual(self.u("!unete https://altamino/chat-publico"),
                         textos.UNETE_OK.format(titulo="Construcciones"))
        self.falso.mis_chats.append("x99")
        self.falso.entradas = []
        self.assertEqual(self.u("!unete https://altamino/chat-publico"),
                         textos.UNETE_LLENO.format(maximo=100))
        self.assertEqual(self.falso.entradas, [])

    def preparar_chats(self):
        ahora = time.time()

        def hace(dias):
            return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ahora - dias * 86400))

        self.falso.mis_chats = [
            {"threadId": "c", "type": 2, "title": "General", "latestActivityTime": hace(90)},
            {"threadId": "viejo", "type": 2, "title": "Viejo", "latestActivityTime": hace(60)},
            {"threadId": "grupo", "type": 1, "title": None, "latestActivityTime": hace(40),
             "membersSummary": [{"uid": "uid-bot", "nickname": "Bigotes"}, {"uid": "a", "nickname": "Ana"},
                                {"uid": "b", "nickname": "Leo"}]},
            {"threadId": "vivo", "type": 2, "title": "Vivo", "latestActivityTime": hace(2)},
            {"threadId": "datos", "type": 2, "title": "Datos", "latestActivityTime": hace(80)},
            {"threadId": "priv", "type": 0, "title": None, "latestActivityTime": hace(100)},
            {"threadId": "sin-fecha", "type": 2, "title": "Raro"},
        ]

    def test_lista_de_chats(self):
        self.preparar_chats()
        self.assertEqual(self.u("!chats"), textos.SOLO_STAFF)
        lista = self.u("!chats", staff=True)
        self.assertIn("Públicos: 5 de 100", lista)
        self.assertIn("Grupos privados: 1 · privados de dos: 1", lista)
        #públicos por nombre, luego los grupos (sin título: con quién está)
        for numero, nombre in enumerate(["Datos", "General", "Raro", "Viejo", "Vivo", "Con Ana y Leo"], 1):
            self.assertIn(f"{numero}. {nombre}", lista)
        self.assertIn("General · 90 días parado (este)", lista)
        self.assertEqual(self.u("!chats hola", staff=True), textos.CHATS_FORMATO)

    def test_salir_por_numero(self):
        self.preparar_chats()
        self.assertEqual(self.u("!chats salir 2", staff=True), textos.CHATS_SIN_LISTA)
        self.u("!chats", staff=True)
        self.assertEqual(self.u("!chats salir", staff=True), textos.CHATS_SALIR_FORMATO)
        self.assertEqual(self.u("!chats salir 40", staff=True), textos.CHATS_NO_HAY_NUMERO)
        self.falso.chats["grupo"] = SimpleNamespace(type=1, title=None)
        self.falso.chats["viejo"] = SimpleNamespace(type=2, title="Viejo")
        with mock.patch("bot.funciones.staff.comandos.PAUSA_AL_SALIR", 0):
            texto = self.u("!chats salir 4 6", staff=True)
        self.assertEqual(self.falso.salidas, ["viejo", "grupo"])
        #se despide antes de irse
        self.assertEqual([c for c, _ in self.falso.enviados], ["viejo", "grupo"])
        self.assertIn("Viejo", texto)

    def test_salir_de_los_privados(self):
        self.preparar_chats()
        self.falso.mis_chats.append({"threadId": "priv-leo", "type": 0, "membersSummary": [{"uid": "b"}]})
        self.falso.mis_chats.append({"threadId": "priv-fichas", "type": 0})
        #Leo juega al dominó: ni su privado ni el grupo donde está; tampoco el chat que Bigotes
        #abrió para mandarle las fichas
        self.db.guardar_ajuste("privado:123:b", "priv-fichas")
        partidas = mock.Mock()
        partidas.jugando_por_privado.return_value = {"b"}
        ctx = contexto(self.db, args=[], autor_id="uid-1", autor_nick="Alex", chat_id="c", es_staff=True,
                       bot_id="uid-bot", sub_client=self.falso, enviar_a=self.falso.enviar_a, partidas=partidas)
        with mock.patch("bot.funciones.staff.comandos.PAUSA_AL_SALIR", 0):
            texto = asyncio.run(comandos.responder("!chats salir privados", ctx))
        self.assertEqual(self.falso.salidas, ["priv"])
        self.assertEqual(texto, textos.privados_dejados(1, 3))
        #sin despedidas una por una
        self.assertEqual(self.falso.enviados, [])
        #sin partidas, de todos
        self.falso.salidas = []
        with mock.patch("bot.funciones.staff.comandos.PAUSA_AL_SALIR", 0):
            self.u("!chats salir privados", staff=True)
        self.assertEqual(self.falso.salidas, ["grupo", "priv", "priv-leo", "priv-fichas"])

    def test_limpiar(self):
        self.preparar_chats()
        #el chat donde se escribe y los que tienen algo con «aquí» no se tocan; tampoco los privados
        with mock.patch("bot.funciones.staff.comandos.PAUSA_AL_SALIR", 0),                 mock.patch("bot.funciones.staff.chats.protegidos", lambda db, actual: {actual, "datos"}):
            texto = self.u("!chats limpiar 30", staff=True)
        self.assertEqual(self.falso.salidas, ["viejo"])
        self.assertIn("Viejo", texto)
        self.assertEqual(self.u("!chats limpiar x", staff=True), textos.CHATS_FORMATO)
        #con menos de 7 días, se usan 7
        self.falso.salidas = []
        with mock.patch("bot.funciones.staff.comandos.PAUSA_AL_SALIR", 0):
            self.u("!chats limpiar 1", staff=True)
        self.assertNotIn("vivo", self.falso.salidas)

    def test_salir(self):
        self.assertEqual(self.u("!salir"), textos.SALIR_NO)
        self.assertEqual(self.falso.salidas, [])
        #el anfitrión del chat sí puede
        self.assertIsNone(self.u("!salir", autor="uid-anfitrion"))
        #y el staff también
        self.assertIsNone(self.u("!salir", staff=True))
        self.assertEqual(self.falso.salidas, ["c", "c"])
        self.assertEqual(self.falso.enviados[0], ("c", textos.DESPEDIDA_SALIR))


if __name__ == "__main__":
    unittest.main()
