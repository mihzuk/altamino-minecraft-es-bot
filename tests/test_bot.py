"""Pruebas sin conexión: simulan mensajes del websocket y capturan las respuestas.

Ejecutar desde la raíz del proyecto:
    python -m unittest
"""

import unittest

from bot import comandos, textos
from bot.config import Config
from main import crear_cliente

UID_BOT = "uid-del-bot"


class SubClientFalso:
    def __init__(self):
        self.enviados = []

    async def send_message(self, chatId, message, replyId=None, mentionUserIds=None):
        self.enviados.append({"chatId": chatId, "mensaje": message, "replyId": replyId})


def evento(texto="", tipo=0, autor="uid-usuario", nick="Steve", comId=123):
    return {"t": 1000, "o": {"ndcId": comId, "chatMessage": {
        "type": tipo, "mediaType": 0, "content": texto, "threadId": "chat-1",
        "messageId": "msg-1", "author": {"uid": autor, "nickname": nick}}}}


class TestComandos(unittest.TestCase):
    def test_comandos_conocidos(self):
        self.assertEqual(comandos.responder("!ayuda"), textos.AYUDA)
        self.assertEqual(comandos.responder("!reglas"), textos.REGLAS)
        self.assertIn(comandos.responder("!consejo"), textos.CONSEJOS)
        self.assertEqual(comandos.responder("!creeper"), textos.CREEPER)

    def test_dado_entre_1_y_6(self):
        for _ in range(50):
            numero = int(comandos.responder("!dado").split()[-1])
            self.assertTrue(1 <= numero <= 6)

    def test_mayusculas_y_argumentos(self):
        self.assertEqual(comandos.responder("!AYUDA"), textos.AYUDA)
        self.assertEqual(comandos.responder("!ayuda por favor"), textos.AYUDA)

    def test_no_son_comandos(self):
        for texto in ["!r", "!", "hola", "", None, "ayuda", "!desconocido"]:
            self.assertIsNone(comandos.responder(texto), texto)


class TestEventos(unittest.IsolatedAsyncioTestCase):
    def preparar(self, comunidad_id=""):
        config = Config(email="", password="", device_id="0" * 82, comunidad_id=comunidad_id)
        client = crear_cliente(config)
        client.set_userId(UID_BOT)
        sub = SubClientFalso()
        client.get_community_client = lambda comId=None, aminoId=None: sub
        return client, sub

    async def test_responde_comando_citando_el_mensaje(self):
        client, sub = self.preparar()
        await client.call(evento("!ayuda"))
        self.assertEqual(len(sub.enviados), 1)
        self.assertEqual(sub.enviados[0]["mensaje"], textos.AYUDA)
        self.assertEqual(sub.enviados[0]["replyId"], "msg-1")
        self.assertEqual(sub.enviados[0]["chatId"], "chat-1")

    async def test_ignora_texto_normal(self):
        client, sub = self.preparar()
        await client.call(evento("hola a todos"))
        self.assertEqual(sub.enviados, [])

    async def test_ignora_sus_propios_mensajes(self):
        client, sub = self.preparar()
        await client.call(evento("!ayuda", autor=UID_BOT))
        self.assertEqual(sub.enviados, [])

    async def test_bienvenida(self):
        client, sub = self.preparar()
        await client.call(evento(tipo=101, nick="Alex"))
        self.assertEqual(sub.enviados[0]["mensaje"], textos.BIENVENIDA.format(nombre="Alex"))

    async def test_filtra_por_comunidad(self):
        client, sub = self.preparar(comunidad_id="999")
        await client.call(evento("!ayuda", comId=123))
        self.assertEqual(sub.enviados, [])
        await client.call(evento("!ayuda", comId=999))
        self.assertEqual(len(sub.enviados), 1)


if __name__ == "__main__":
    unittest.main()
