"""Pruebas: Utilidades."""

import asyncio
import time
import unittest

from bot import comandos, textos, version
from bot.funciones.utilidades import textos as textos_utilidades
from tests.ayudantes import (
    SubClientRutas,
    contexto,
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestUtilidades(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        self.enviados = []
        for uid, nick in (("uid-1", "Alex"), ("uid-2", "Steve")):
            self.db.registrar_mensaje("123", uid, nick)

    def test_version_disponible_para_cualquier_usuario(self):
        self.assertEqual(
            self.u("!version"),
            textos_utilidades.VERSION_BIGOTES.format(version=version.VERSION),
        )

    async def _enviar_a(self, chat_id, texto, menciones=None):
        self.enviados.append((chat_id, texto, menciones))

    def u(self, texto, autor="uid-1", nick="Alex", staff=False, chat="c", respondido=None, menciones=()):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, es_staff=staff, chat_id=chat,
                       respondido=respondido, menciones=list(menciones), enviar_a=self._enviar_a, bot_id="uid-bot")
        respuesta = comandos.responder(texto, ctx)
        if asyncio.iscoroutine(respuesta):
            respuesta = asyncio.run(respuesta)
        return respuesta

    def test_tags(self):
        self.assertEqual(self.u("!tag crear ip-server mc.ejemplo.com"), textos.SOLO_STAFF)
        self.assertEqual(self.u("!tag crear ip-server mc.ejemplo.com", staff=True), textos.TAG_OK.format(nombre="ip-server"))
        self.assertEqual(self.u("!tag ip-server"), "mc.ejemplo.com")
        self.assertIn("!ip-server", self.u("!tags"))
        #no puede pisar un comando del bot ni tener un nombre raro
        self.assertEqual(self.u("!tag crear perfil hola", staff=True), textos.TAG_NOMBRE_MALO)
        self.assertEqual(self.u("!tag crear 1abc hola", staff=True), textos.TAG_NOMBRE_MALO)
        self.assertEqual(self.u("!tag borrar ip-server", staff=True), textos.TAG_BORRADO.format(nombre="ip-server"))
        self.assertEqual(self.u("!tag ip-server"), textos.TAG_NO_EXISTE)

    def test_citas(self):
        self.assertEqual(self.u("!cita"), textos.CITAS_VACIO)
        respondido = {"user_id": "uid-2", "nickname": "Steve", "texto": "  Los creepers   también lloran  "}
        self.assertEqual(self.u("!cita", respondido=respondido), textos.CITA_GUARDADA.format(numero=1, nombre="Steve"))
        #la misma no se guarda dos veces, ni las de Bigotes
        self.assertEqual(self.u("!cita", respondido=respondido), textos.CITA_NO_VALE)
        self.assertEqual(self.u("!cita", respondido={"user_id": "uid-bot", "texto": "miau"}), textos.CITA_NO_VALE)
        self.assertIn("«Los creepers también lloran»", self.u("!cita"))
        self.assertIn("Steve", self.u("!cita @Steve", menciones=["uid-2"]))
        self.assertEqual(self.u("!cita @Alex", menciones=["uid-1"]), textos.CITAS_VACIO)
        self.assertEqual(self.u("!cita borrar 1"), textos.SOLO_STAFF)
        self.assertEqual(self.u("!cita borrar 1", staff=True), textos.CITA_BORRADA)

    def test_sugerencias(self):
        #el staff elige su chat
        self.assertEqual(self.u("!sugerencias aquí", staff=True, chat="chat-staff"), textos.SUGERENCIAS_AQUI)
        self.assertEqual(self.u("!sugerir un evento de parkour", chat="general"), textos.SUGERIR_OK.format(numero=1))
        chat, texto, _ = self.enviados[-1]
        self.assertEqual(chat, "chat-staff")
        self.assertIn("un evento de parkour", texto)
        self.assertIn("un evento de parkour", self.u("!sugerencias", staff=True, chat="chat-staff"))
        #aceptarla avisa en el chat donde se hizo, mencionando a quien la hizo
        respuesta = self.u("!sugerencia aceptar 1 ¡el sábado!", staff=True, chat="chat-staff")
        self.assertEqual(respuesta, textos.SUGERENCIA_AVISADA.format(numero=1))
        chat, texto, menciones = self.enviados[-1]
        self.assertEqual((chat, menciones), ("general", ["uid-1"]))
        self.assertIn("¡el sábado!", texto)
        self.assertEqual(self.u("!sugerencia aceptar 1", staff=True), textos.SUGERENCIA_NO_EXISTE)
        self.assertEqual(self.u("!sugerencias", staff=True), textos.SUGERENCIAS_VACIO)

    def test_como_mucho_tres_sugerencias_pendientes(self):
        for i in range(3):
            self.u(f"!sugerir idea {i}")
        self.assertEqual(self.u("!sugerir otra"), textos.SUGERIR_NO.format(maximo=3))
        #sin texto tampoco vale
        self.assertEqual(self.u("!sugerir", autor="uid-2", nick="Steve"), textos.SUGERIR_NO.format(maximo=3))


if __name__ == "__main__":
    unittest.main()


class TestPingUptimeCoas(unittest.TestCase):
    def pedir(self, texto, sub_client=None, chat_id="chat-1", **datos):
        ctx = contexto(sub_client=sub_client, chat_id=chat_id, texto=texto, **datos)
        respuesta = comandos.responder(texto, ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def test_ping(self):
        sub = SubClientRutas({"/chat/thread/chat-1": {"thread": {"threadId": "chat-1"}}})
        texto = self.pedir("!ping", sub, encendido_desde=time.time() - 3600)
        self.assertRegex(texto, r"me contesta en \d+ ms")
        self.assertIn("1 h", texto)
        self.assertEqual(sub.rutas(), ["/x123/s/chat/thread/chat-1"])
        self.assertIn("no me contesta", self.pedir("!ping", SubClientRutas(fallos={"chat-1": ConnectionError()})))
        self.assertIn("no me contesta", self.pedir("!ping"))

    def test_uptime(self):
        texto = self.pedir("!uptime", encendido_desde=time.time() - 7200, comandos_respondidos=42)
        self.assertIn("2 h", texto)
        self.assertIn("42 comandos", texto)

    def test_coas(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-alex", "Alex")
        sub = SubClientRutas({"/chat/thread/chat-1": {"thread": {
            "author": {"uid": "uid-steve", "nickname": "Steve"},
            "extensions": {"coHost": ["uid-steve", "uid-alex", "uid-alex"]}}}})
        texto = self.pedir("!coas", sub, db=db)
        self.assertIn("Anfitrión: Steve", texto)
        #una vez, aunque AltAmino lo repita
        self.assertTrue(texto.endswith("Coanfitriones: Alex"), texto)
        sin = SubClientRutas({"/chat/thread/chat-1": {"thread": {"author": {"uid": "u", "nickname": "Notch"}}}})
        self.assertIn("Coanfitriones: ninguno", self.pedir("!coas", sin))
        self.assertEqual(self.pedir("!coas", SubClientRutas(fallos={"chat-1": ConnectionError()})), textos.COAS_ERROR)
        self.assertEqual(self.pedir("!coas"), textos.COAS_ERROR)


class ClienteEnlaces:
    """El cliente general, solo con get_from_link: cada enlace apunta a lo que diga el diccionario."""

    def __init__(self, enlaces):
        self.enlaces = enlaces

    async def get_from_link(self, enlace):
        from types import SimpleNamespace
        if enlace not in self.enlaces:
            raise ValueError("no existe")
        com, tipo, objeto = self.enlaces[enlace]
        return SimpleNamespace(comId=com, objectType=tipo, objectId=objeto)


class TestEnlace(unittest.TestCase):
    def test_que_es_cada_enlace(self):
        cliente = ClienteEnlaces({"b": (123, 1, "b1"), "c": (123, 12, "c1"), "w": (123, 2, "w1"),
                                  "p": (123, 0, "uid-alex"), "otra": (150, 1, "b9"), "com": (150, 16, "150"), "esta": (123, 16, "123"),
                                  "raro": (123, 99, "x")})
        sub = SubClientRutas({
            "/blog/b1": {"blog": {"title": "Mi casa en el árbol", "author": {"nickname": "Steve"}}},
            "/chat/thread/c1": {"thread": {"title": "Chat General", "author": {"nickname": "Notch"}}},
            "/item/w1": {"item": {"label": "Creeper", "author": {"nickname": "Alex"}}},
        })
        db = nueva_db()
        db.registrar_mensaje("123", "uid-alex", "Alex")

        def pedir(enlace):
            ctx = contexto(db=db, sub_client=sub, cliente=cliente, args=[enlace], texto="!enlace " + enlace)
            return asyncio.run(comandos.responder("!enlace " + enlace, ctx))
        self.assertEqual(pedir("b"), textos.enlace("un blog", "Mi casa en el árbol", "Steve"))
        self.assertEqual(pedir("c"), textos.enlace("un chat", "Chat General", "Notch"))
        self.assertEqual(pedir("w"), textos.enlace("una entrada del catálogo", "Creeper", "Alex"))
        self.assertEqual(pedir("p"), "Es el perfil de Alex.")
        self.assertEqual(pedir("otra"), textos.ENLACE_OTRA_COMUNIDAD.format(comunidad=150))
        self.assertEqual(pedir("com"), textos.ENLACE_COMUNIDAD.format(comunidad=150))
        self.assertEqual(pedir("esta"), textos.ENLACE_ESTA_COMUNIDAD)
        self.assertEqual(pedir("raro"), textos.ENLACE_NO_SE)
        self.assertEqual(pedir("nada"), textos.ENLACE_NO_SE)
        #si no se puede leer, se dice qué es sin el nombre
        roto = SubClientRutas(fallos={"/blog/b1": ConnectionError("502")})
        ctx = contexto(db=db, sub_client=roto, cliente=cliente, args=["b"], texto="!enlace b")
        self.assertEqual(asyncio.run(comandos.responder("!enlace b", ctx)), "Es un blog.")
        self.assertEqual(asyncio.run(comandos.responder("!enlace", contexto())), textos.ENLACE_FORMATO)
