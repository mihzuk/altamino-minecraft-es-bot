"""El orden en que Bigotes atiende cada mensaje (Mensajes.procesar_mensaje).

Un mismo mensaje puede servir para varias cosas: "a" es una respuesta de la trivia y también
una letra del ahorcado; "!dado" es un comando aunque haya una trivia en marcha. Estas pruebas
fijan quién gana en cada caso, para poder reorganizar el código sin cambiar lo que hace:

1. todo mensaje se cuenta, y pasa por el automod
2. la trivia en marcha
3. los juegos en marcha (partidas, blackjack, encadenada, adivina, ahorcado), si no es un comando
4. si no es un comando: la IA cuando mencionan a Bigotes
5. un comando que no existe: los tags del staff
6. los comandos (solo ellos gastan el anti-spam)
"""

import unittest
import unittest.mock as mock

from bot.dibujo.estilo import mencion
from bot.funciones.comunidad import equipo, ranking
from bot.funciones.juegos.trivia import PREGUNTAS
from bot.funciones.utilidades import tags
from bot.nucleo.config import Config
from bot.nucleo.db import BaseDeDatos
from main import crear_cliente
from tests.amino.test_eventos import UID_BOT, SubClientFalso, evento


class TestPrecedencia(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        ranking.olvidar()
        equipo.olvidar()

    def preparar(self):
        config = Config(email="", password="", device_id="0" * 82, comunidad_id="", espera_comandos=0)
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)
        client = crear_cliente(config, self.db)
        client.set_userId(UID_BOT)
        sub = SubClientFalso()
        client.get_community_client = lambda comId=None, aminoId=None: sub
        return client, sub

    async def trivia_con_la_a(self, client):
        """Empieza una trivia cuya respuesta correcta es la a (sin barajar)."""
        with mock.patch("bot.funciones.juegos.trivia.random.Random.choice", lambda self, s: PREGUNTAS[0]), \
             mock.patch("bot.funciones.juegos.trivia.random.Random.shuffle", lambda self, s: None):
            await client.call(evento("!trivia"))

    async def test_la_trivia_va_antes_que_el_ahorcado(self):
        client, sub = self.preparar()
        await client.call(evento("!ahorcado"))
        await self.trivia_con_la_a(client)
        antes = len(sub.enviados)
        #"a" vale para los dos: se la queda la trivia, y el ahorcado no se entera
        await client.call(evento("a", autor="uid-2", nick="Alex"))
        self.assertEqual(len(sub.enviados), antes + 1)
        self.assertIn(f"¡{mencion('Alex')} ha acertado!", sub.enviados[-1]["mensaje"])
        #acabada la trivia, una letra ya es para el ahorcado
        await client.call(evento("z", autor="uid-2", nick="Alex"))
        self.assertIn("ᴀʜᴏʀᴄᴀᴅᴏ", sub.enviados[-1]["mensaje"])

    async def test_un_comando_no_es_una_respuesta_ni_un_movimiento(self):
        client, sub = self.preparar()
        await client.call(evento("!ahorcado"))
        await self.trivia_con_la_a(client)
        await client.call(evento("!dado", autor="uid-2", nick="Alex"))
        self.assertIn("dado", sub.enviados[-1]["mensaje"])
        #la trivia sigue abierta: su respuesta aún cuenta
        await client.call(evento("a", autor="uid-2", nick="Alex"))
        self.assertIn(f"¡{mencion('Alex')} ha acertado!", sub.enviados[-1]["mensaje"])

    async def test_todo_se_cuenta_aunque_lo_atienda_un_juego(self):
        client, sub = self.preparar()
        await self.trivia_con_la_a(client)
        await client.call(evento("a", autor="uid-2", nick="Alex"))
        await client.call(evento("hola", autor="uid-2", nick="Alex"))
        self.assertEqual(self.db.usuario("123", "uid-2").mensajes, 2)

    async def test_el_automod_mira_tambien_los_comandos(self):
        client, sub = self.preparar()
        self.db.guardar_ajuste("config:automod", "si")
        self.db.guardar_ajuste("modlog_chat:123", "chat-staff")
        self.db.ejecutar("INSERT INTO filtro_palabras (com_id, palabra) VALUES ('123', 'tonto')")
        await client.call(evento("!dado tonto", rol=0))
        avisos = [e for e in sub.enviados if e["chatId"] == "chat-staff"]
        self.assertEqual(len(avisos), 1)
        #y el comando se contesta igual
        self.assertIn("dado", [e for e in sub.enviados if e["chatId"] == "chat-1"][-1]["mensaje"])

    async def test_un_comando_de_verdad_gana_a_un_tag(self):
        client, sub = self.preparar()
        #un tag con el nombre de un comando no se usa nunca (el comando va primero)
        self.db.ejecutar("INSERT INTO tags (com_id, nombre, texto, autor_id, creado) VALUES ('123', 'dado', 'del tag', 'staff', 0)")
        await client.call(evento("!dado"))
        self.assertNotIn("del tag", sub.enviados[-1]["mensaje"])
        tags.crear(self.db, "123", "ip", "mc.ejemplo.com", "staff")
        await client.call(evento("!ip"))
        self.assertIn("mc.ejemplo.com", sub.enviados[-1]["mensaje"])

    async def test_si_no_es_comando_ni_juego_no_contesta(self):
        client, sub = self.preparar()
        await client.call(evento("hola a todos"))
        await client.call(evento("!noexiste"))
        self.assertEqual(sub.enviados, [])


if __name__ == "__main__":
    unittest.main()
