"""Lo que comparten las pruebas: bases de datos en memoria (se cierran solas al acabar cada
módulo, con tearDownModule), el contexto de un comando y AltAmino de mentira."""

import asyncio
import io
import unittest
from datetime import UTC
from types import SimpleNamespace

from zarpa.clients._async.sub_client import SubClient

from bot import comandos
from bot.nucleo.db import BaseDeDatos

#todas las bases de datos que abren las pruebas, para cerrarlas al final
_ABIERTAS = []


def nueva_db(**datos):
    db = BaseDeDatos(**datos)
    _ABIERTAS.append(db)
    return db


def tearDownModule():
    for db in _ABIERTAS:
        db.cerrar()


def contexto(db=None, **datos):
    valores = {"args": [], "autor_id": "uid-steve", "autor_nick": "Steve", "com_id": "123",
               "db": db or nueva_db()}
    valores.update(datos)
    return comandos.Contexto(**valores)


def responder(texto, **datos):
    return comandos.responder(texto, contexto(**datos))


class SubClientDeMentira(SubClient):
    """El SubClient de verdad de la librería, pero sin red: todas sus peticiones van a la
    make_async_request de cada doble. Así las pruebas recorren también el código de la librería
    (las funciones que usa bot/amino/api.py), no solo el de Bigotes."""

    comId = 123
    #la cuenta del bot (en la librería es una propiedad que se lee de la conexión)
    userId = "uid-bot"

    def __init__(self):
        #sin llamar al de SubClient: aquí no hay cliente ni conexión
        self.req = self


class RespuestaFalsa:
    def __init__(self, datos):
        self._datos = datos

    async def json(self):
        return self._datos


class SubClientRutas(SubClientDeMentira):
    """AltAmino de mentira que contesta según cómo acaba la ruta: respuestas {"/check-in": {...}}
    y fallos {"/rpg-mode": Exception(...)}. Apunta cada petición (método, ruta, datos)."""

    def __init__(self, respuestas=None, fallos=None):
        super().__init__()
        self.peticiones = []
        self.respuestas = respuestas or {}
        self.fallos = fallos or {}

    async def make_async_request(self, metodo, ruta, datos=None, **opciones):
        self.peticiones.append((metodo, ruta, datos))
        for final, error in self.fallos.items():
            if ruta.endswith(final):
                raise error
        for final, respuesta in self.respuestas.items():
            if ruta.endswith(final):
                return RespuestaFalsa(respuesta)
        return RespuestaFalsa({})

    def rutas(self, metodo=None):
        return [r for m, r, _ in self.peticiones if metodo is None or m == metodo]


class SubClientRanking(SubClientDeMentira):
    """Imita al servidor de AltAmino respondiendo al ranking y al historial de un chat."""

    def __init__(self, usuarios=None, falla=False):
        super().__init__()
        self.rutas = []
        self.req = self
        self._usuarios = usuarios or []
        self._falla = falla
        self.historial = []

    async def make_async_request(self, metodo, ruta, datos=None, **opciones):
        self.rutas.append(ruta)
        if self._falla:
            raise ConnectionError("502")
        if "/message" in ruta:
            return RespuestaFalsa({"messageList": self.historial})
        return RespuestaFalsa({"userProfileList": self._usuarios})


def top(texto, **datos):
    return asyncio.run(responder(texto, **datos))


def foto_de_prueba(formato="PNG", fotogramas=1) -> bytes:
    from PIL import Image
    salida = io.BytesIO()
    imagenes = [Image.new("RGB", (64, 64), (200, 100, 50 + i * 40)) for i in range(fotogramas)]
    imagenes[0].save(salida, format=formato, save_all=fotogramas > 1, append_images=imagenes[1:])
    return salida.getvalue()


def abrir(jpeg: bytes):
    from PIL import Image
    imagen = Image.open(io.BytesIO(jpeg))
    imagen.load()
    return imagen


async def sin_fotos(enlaces):
    return [None] * len(enlaces)


def miembro(uid, hace_horas=1.0, nick=None):
    from datetime import datetime
    momento = datetime.fromtimestamp(1_800_000_000 - hace_horas * 3600, tz=UTC)
    return {"uid": uid, "nickname": nick or uid, "createdTime": momento.strftime("%Y-%m-%dT%H:%M:%SZ")}


class ClienteChatsFalso(SubClientDeMentira):
    """Lo mínimo de AltAmino para !unete y !salir: enlaces, chats y entrar o salir."""

    def __init__(self):
        super().__init__()
        #enlace -> (tipo de objeto, id, comunidad)
        self.enlaces = {"https://altamino/chat-publico": (12, "chat-pub", "123"),
                        "https://altamino/chat-privado": (12, "chat-priv", "123"),
                        "https://altamino/otra": (12, "chat-otra", "999"),
                        "https://altamino/blog": (1, "blog-1", "123")}
        self.chats = {"chat-pub": SimpleNamespace(type=2, title="Construcciones", author=None),
                      "chat-priv": SimpleNamespace(type=0, title="Secreto", author=None),
                      "c": SimpleNamespace(type=2, title="General",
                                           author=SimpleNamespace(userId="uid-anfitrion"))}
        self.mis_chats = ["c"]
        self.entradas, self.salidas, self.enviados = [], [], []
        #la lista de chats del bot se pide directamente al servidor
        self.req = self

    async def get_from_link(self, enlace):
        if enlace not in self.enlaces:
            raise ValueError("enlace desconocido")
        tipo, objeto, com = self.enlaces[enlace]
        return SimpleNamespace(objectType=tipo, objectId=objeto, comId=com)

    async def get_chat(self, chat_id):
        return self.chats[chat_id]

    async def make_async_request(self, metodo, ruta, datos=None, **opciones):
        assert "type=joined-me" in ruta
        lista = [c if isinstance(c, dict) else {"threadId": c, "type": 2} for c in self.mis_chats]

        class Respuesta:
            async def json(self):
                return {"threadList": lista}

        return Respuesta()

    async def join_chat(self, chat_id):
        self.entradas.append(chat_id)

    async def leave_chat(self, chat_id):
        self.salidas.append(chat_id)

    async def enviar_a(self, chat_id, texto):
        self.enviados.append((chat_id, texto))


class AltAminoMantenimientoFalso(SubClientDeMentira):
    """Lo mínimo para el mantenimiento: lista de chats, biografía y mensajes."""

    def __init__(self):
        super().__init__()
        self.req = self
        self.biografia = "¡Miau! Soy Bigotes"
        #chats del bot: (id, tipo); el privado (tipo 0) no recibe avisos
        self.chats = [("chat-general", 2), ("chat-grupo", 1), ("chat-privado", 0)]
        self.enviados = []
        self.userId = "uid-bot"

    async def make_async_request(self, metodo, ruta, datos=None, **opciones):
        if "type=joined-me" in ruta:
            respuesta = {"threadList": [{"threadId": c, "type": t} for c, t in self.chats]}
        elif "/s/user-profile/" in ruta and metodo == "GET":
            respuesta = {"userProfile": {"content": self.biografia}}
        elif "/s/user-profile/" in ruta and metodo == "POST":
            self.biografia = datos["content"]
            respuesta = {}
        else:
            raise AssertionError(ruta)

        class Json:
            async def json(self):
                return respuesta

        return Json()

    async def send_message(self, chat_id, texto):
        self.enviados.append((chat_id, texto))

    async def enviar_a(self, chat_id, texto):
        self.enviados.append((chat_id, texto))

    def get_community_client(self, com_id):
        return self


if __name__ == "__main__":
    unittest.main()
