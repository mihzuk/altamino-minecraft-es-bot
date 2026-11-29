"""Pruebas sin conexión: simulan mensajes del websocket y capturan las respuestas.

Necesitan altamino instalado (pip install -r requirements.txt).
"""

import unittest
from unittest import mock

from bot import textos
from bot.config import Config
from main import crear_cliente

UID_BOT = "uid-del-bot"


class SubClientFalso:
    def __init__(self):
        self.enviados = []

    async def send_message(self, chatId, message, replyId=None, mentionUserIds=None):
        self.enviados.append({"chatId": chatId, "mensaje": message, "replyId": replyId})


def evento(texto="", tipo=0, autor="uid-usuario", nick="Steve", comId=123, chat="chat-1"):
    return {"t": 1000, "o": {"ndcId": comId, "chatMessage": {
        "type": tipo, "mediaType": 0, "content": texto, "threadId": chat,
        "messageId": "msg-1", "author": {"uid": autor, "nickname": nick}}}}


class TestEventos(unittest.IsolatedAsyncioTestCase):
    def preparar(self, comunidad_id="", espera=3.0):
        config = Config(email="", password="", device_id="0" * 82,
                        comunidad_id=comunidad_id, espera_comandos=espera)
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

    async def test_antispam_comandos(self):
        client, sub = self.preparar()
        for _ in range(5):
            await client.call(evento("!dado"))
        #5 comandos seguidos del mismo usuario, solo contesta al primero
        self.assertEqual(len(sub.enviados), 1)
        #otro usuario sí puede usarlo
        await client.call(evento("!dado", autor="uid-otro"))
        self.assertEqual(len(sub.enviados), 2)

    async def test_antispam_deja_pasar_tras_esperar(self):
        ahora = [100.0]
        with mock.patch("bot.antispam.time.monotonic", lambda: ahora[0]):
            client, sub = self.preparar()
            await client.call(evento("!dado"))
            ahora[0] += 4
            await client.call(evento("!dado"))
        self.assertEqual(len(sub.enviados), 2)

    async def test_texto_normal_no_gasta_el_limite(self):
        #hablar normal no cuenta, solo los comandos
        client, sub = self.preparar()
        await client.call(evento("hola"))
        await client.call(evento("!ayuda"))
        self.assertEqual(len(sub.enviados), 1)

    async def test_no_repite_bienvenida_si_entra_y_sale(self):
        client, sub = self.preparar()
        await client.call(evento(tipo=101, nick="Alex"))
        await client.call(evento(tipo=101, nick="Alex"))
        self.assertEqual(len(sub.enviados), 1)


if __name__ == "__main__":
    unittest.main()
