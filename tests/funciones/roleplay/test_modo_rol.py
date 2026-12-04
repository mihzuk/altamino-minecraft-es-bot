"""Pruebas de !rol (el modo rol de AltAmino en un chat) y !narrar (Bigotes habla como su
personaje narrador)."""

import asyncio
import unittest

from bot import comandos, textos
from bot.funciones.roleplay.comandos import CLAVE_NARRADOR
from tests.ayudantes import SubClientRutas, contexto, nueva_db, tearDownModule  # noqa: F401


def pedir(texto, sub_client, staff=True, db=None, chat_id="chat-1"):
    ctx = contexto(db=db, es_staff=staff, sub_client=sub_client, chat_id=chat_id, texto=texto)
    respuesta = comandos.responder(texto, ctx)
    return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta


class TestModoRol(unittest.TestCase):
    def test_activar_y_desactivar(self):
        sub = SubClientRutas()
        self.assertEqual(pedir("!rol activar", sub), textos.ROL_ACTIVADO)
        self.assertEqual(pedir("!rol DESACTIVAR", sub), textos.ROL_DESACTIVADO)
        self.assertEqual(sub.peticiones, [("POST", "/x123/s/chat/thread/chat-1/rpg-mode", {"enabled": True}),
                                          ("POST", "/x123/s/chat/thread/chat-1/rpg-mode", {"enabled": False})])

    def test_formato_staff_y_errores(self):
        self.assertEqual(pedir("!rol activar", SubClientRutas(), staff=False), textos.SOLO_STAFF)
        self.assertEqual(pedir("!rol activar", None), textos.ROL_SIN_CONEXION)
        self.assertEqual(pedir("!rol", SubClientRutas()), textos.ROL_FORMATO)
        self.assertEqual(pedir("!rol activar", SubClientRutas(), chat_id=""), textos.ROL_FORMATO)
        no_host = SubClientRutas(fallos={"/rpg-mode": PermissionError("Only the host can do this")})
        self.assertEqual(pedir("!rol activar", no_host), textos.ROL_NO_ANFITRION)
        sin_red = SubClientRutas(fallos={"/rpg-mode": ConnectionError("502")})
        self.assertEqual(pedir("!rol activar", sin_red), textos.ROL_SIN_CONEXION)


class TestNarrar(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()

    def test_crea_el_narrador_una_vez(self):
        sub = SubClientRutas({"/chat-persona": {"persona": {"personaId": "p1"}}, "/message": {"message": {}}})
        self.assertIsNone(pedir("!narrar La tormenta llegó\nal pueblo...", sub, db=self.db))
        self.assertIsNone(pedir("!narrar Y siguió lloviendo.", sub, db=self.db))
        self.assertEqual(self.db.ajuste(CLAVE_NARRADOR + "123"), "p1")
        #la lista de personajes (vacía), crear el narrador y dos mensajes como él
        self.assertEqual([m for m, _, _ in sub.peticiones], ["GET", "POST", "POST", "POST"])
        creado = sub.peticiones[1][2]
        self.assertEqual((creado["name"], creado["ndcId"]), (textos.NARRADOR, 123))
        mensaje = sub.peticiones[2][2]
        self.assertEqual(mensaje["content"], "La tormenta llegó\nal pueblo...")
        self.assertEqual(mensaje["extensions"], {"altaminoPersona": {"personaId": "p1"}})

    def test_usa_el_que_ya_existe(self):
        sub = SubClientRutas({"/chat-persona": {"personaList": [{"personaId": "otro", "name": "Pirata"},
                                                                {"personaId": "p9", "name": textos.NARRADOR}]}})
        self.assertIsNone(pedir("!narrar Érase una vez", sub, db=self.db))
        self.assertEqual(sub.peticiones[-1][2]["extensions"], {"altaminoPersona": {"personaId": "p9"}})
        self.assertEqual(len(sub.peticiones), 2)

    def test_errores(self):
        self.assertEqual(pedir("!narrar hola", SubClientRutas(), staff=False), textos.SOLO_STAFF)
        self.assertEqual(pedir("!narrar hola", None), textos.ROL_SIN_CONEXION)
        self.assertEqual(pedir("!narrar", SubClientRutas()), textos.NARRAR_FORMATO)
        #AltAmino no devuelve el personaje creado
        self.assertEqual(pedir("!narrar hola", SubClientRutas(), db=self.db), textos.NARRAR_ERROR)
        #si el chat no tiene el modo rol, falla y se olvida el narrador apuntado
        self.db.guardar_ajuste(CLAVE_NARRADOR + "123", "p1")
        sub = SubClientRutas(fallos={"/message": PermissionError("rpg mode off")})
        self.assertEqual(pedir("!narrar hola", sub, db=self.db), textos.NARRAR_ERROR)
        self.assertFalse(self.db.ajuste(CLAVE_NARRADOR + "123"))


if __name__ == "__main__":
    unittest.main()
