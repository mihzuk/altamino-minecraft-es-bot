"""Pruebas de comandos, base de datos, anti-spam y config. No necesitan tener altamino instalado.

Ejecutar desde la raíz del proyecto:
    python -m unittest
"""

import os
import re
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest import mock

from bot import comandos, estilo, textos
from bot.antispam import Limitador
from bot.config import cargar_env
from bot.db import BaseDeDatos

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


class TestComandos(unittest.TestCase):
    def test_comandos_conocidos(self):
        self.assertEqual(responder("!ayuda"), textos.AYUDA)
        self.assertEqual(responder("!reglas"), textos.REGLAS)
        consejo = responder("!consejo")
        self.assertTrue(consejo.startswith(textos.TITULO_CONSEJO))
        self.assertIn(consejo.split("\n", 1)[1], textos.CONSEJOS)
        self.assertEqual(responder("!creeper"), textos.CREEPER)

    def test_dado_entre_1_y_6(self):
        for _ in range(50):
            numero = int(re.search(r"\d+", responder("!dado")).group())
            self.assertTrue(1 <= numero <= 6)

    def test_mayusculas_y_argumentos(self):
        self.assertEqual(responder("!AYUDA"), textos.AYUDA)
        self.assertEqual(responder("!ayuda por favor"), textos.AYUDA)

    def test_no_son_comandos(self):
        for texto in ["!r", "!", "hola", "", None, "ayuda", "!desconocido"]:
            self.assertIsNone(responder(texto), texto)

    def test_separa_nombre_y_argumentos(self):
        self.assertEqual(comandos.separar("!Perfil @Alex  hola"), ("perfil", ["@Alex", "hola"]))
        self.assertIsNone(comandos.separar("perfil"))

    def test_la_ayuda_lista_todos_los_comandos(self):
        #si añado un comando y me olvido de ponerlo en la ayuda, esta prueba falla
        for nombre, cmd in comandos.COMANDOS.items():
            ayuda = textos.AYUDA_STAFF if cmd.solo_staff else textos.AYUDA
            self.assertIn(textos.PREFIJO + nombre, ayuda)


class TestEstilo(unittest.TestCase):
    def test_quitar_formato_solo_al_principio_de_linea(self):
        texto = "[CB]Título\n[I]cursiva\ntexto con [B] en medio"
        self.assertEqual(estilo.quitar_formato(texto), "Título\ncursiva\ntexto con [B] en medio")

    def test_versalitas_respeta_los_huecos_y_quita_tildes(self):
        self.assertEqual(estilo.versalitas("Ficha de {nombre}"), "ꜰɪᴄʜᴀ ᴅᴇ {nombre}")
        self.assertEqual(estilo.versalitas("Día"), "ᴅɪᴀ")

    def test_los_comandos_de_la_ayuda_se_pueden_escribir(self):
        #los comandos tienen que ir en letra normal, no en versalitas
        self.assertIn("!perfil", textos.AYUDA)

    def test_los_mensajes_largos_usan_formato(self):
        for texto in (textos.AYUDA, textos.REGLAS, textos.BIENVENIDA):
            self.assertTrue(texto.startswith(estilo.MARCO_ARRIBA))


class TestStaff(unittest.TestCase):
    def test_comando_de_staff_bloqueado_para_miembros(self):
        self.assertEqual(responder("!estado"), textos.SOLO_STAFF)

    def test_comando_de_staff_para_staff(self):
        respuesta = responder("!estado", es_staff=True, encendido_desde=time.time() - 3700,
                              comandos_respondidos=7)
        self.assertIn("1 h 1 min", respuesta)
        self.assertIn("7", respuesta)

    def test_la_ayuda_del_staff_incluye_sus_comandos(self):
        self.assertNotIn("!estado", responder("!ayuda"))
        self.assertIn("!estado", responder("!ayuda", es_staff=True))


class TestPerfil(unittest.TestCase):
    def test_perfil_propio(self):
        db = nueva_db(reloj=lambda: 1_700_000_000)
        db.registrar_mensaje("123", "uid-steve", "Steve")
        db.registrar_mensaje("123", "uid-steve", "Steve")
        respuesta = responder("!perfil", db=db)
        self.assertIn("Steve", respuesta)
        self.assertIn("ᴍᴇɴꜱᴀᴊᴇꜱ — 2", respuesta)
        self.assertIn(time.strftime("%d/%m/%Y", time.localtime(1_700_000_000)), respuesta)

    def test_perfil_de_otro_por_mencion(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-alex", "Alex")
        respuesta = responder("!perfil @Alex", db=db, menciones=["uid-alex"])
        self.assertIn("Alex", respuesta)

    def test_perfil_del_propio_bot(self):
        respuesta = responder("!perfil @Bigotes", menciones=["uid-bot"], bot_id="uid-bot")
        self.assertEqual(respuesta, textos.PERFIL_YO)

    def test_perfil_con_datos_nativos(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-steve", "Steve")
        nativo = SimpleNamespace(level=7, reputation=1234567, nickname="Steve")
        respuesta = responder("!perfil", db=db, perfil_nativo=nativo)
        self.assertIn("ɴɪᴠᴇʟ — 7", respuesta)
        self.assertIn("ʀᴇᴘᴜᴛᴀᴄɪᴏɴ — 1.234.567", respuesta)
        self.assertIn("ᴍᴇɴꜱᴀᴊᴇꜱ — 1", respuesta)

    def test_perfil_solo_con_datos_nativos(self):
        #alguien que Bigotes no ha visto escribir, pero AltAmino sí conoce
        nativo = SimpleNamespace(level=2, reputation=10, nickname="Nuevo")
        respuesta = responder("!perfil", perfil_nativo=nativo)
        self.assertIn("Nuevo", respuesta)
        self.assertNotIn("ᴍᴇɴꜱᴀᴊᴇꜱ", respuesta)

    def test_perfil_desconocido(self):
        self.assertEqual(responder("!perfil"), textos.PERFIL_DESCONOCIDO)


class TestBaseDeDatos(unittest.TestCase):
    def test_cuenta_mensajes_y_guarda_el_ultimo_nick(self):
        ahora = [1000]
        db = nueva_db(reloj=lambda: ahora[0])
        db.registrar_mensaje("123", "uid-1", "Steve")
        ahora[0] = 2000
        db.registrar_mensaje("123", "uid-1", "SteveMinero")
        usuario = db.usuario("123", "uid-1")
        self.assertEqual(usuario.mensajes, 2)
        self.assertEqual(usuario.nickname, "SteveMinero")
        self.assertEqual(usuario.primera_vez, 1000)
        self.assertEqual(usuario.ultimo_mensaje, 2000)

    def test_cada_comunidad_por_separado(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-1", "Steve")
        db.registrar_mensaje(456, "uid-1", "Steve")
        self.assertEqual(db.contar_usuarios("123"), 1)
        self.assertEqual(db.contar_usuarios("456"), 1)
        self.assertIsNone(db.usuario("789", "uid-1"))

    def test_actualizar_nivel_devuelve_el_anterior(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-1", "Steve")
        self.assertIsNone(db.actualizar_nivel("123", "uid-1", 4))
        self.assertEqual(db.actualizar_nivel("123", "uid-1", 5), 4)
        self.assertEqual(db.usuario("123", "uid-1").nivel, 5)

    def test_una_base_de_datos_vieja_se_actualiza_sola(self):
        import sqlite3

        from bot import db as modulo_db
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "vieja.db")
            #creo una base de datos como la de la versión anterior, sin la columna nivel
            con = sqlite3.connect(ruta)
            con.executescript(modulo_db.MIGRACIONES[0])
            con.execute("PRAGMA user_version = 1")
            con.execute("INSERT INTO usuarios VALUES ('123', 'uid-1', 'Steve', 1, 1, 9)")
            con.commit()
            con.close()
            db = BaseDeDatos(ruta)
            self.assertEqual(db.usuario("123", "uid-1").mensajes, 9)
            self.assertIsNone(db.usuario("123", "uid-1").nivel)
            db.cerrar()

    def test_los_datos_sobreviven_a_un_reinicio(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "sub", "bot.db")
            db = BaseDeDatos(ruta)
            db.registrar_mensaje("123", "uid-1", "Steve")
            db.cerrar()
            db = BaseDeDatos(ruta)
            self.assertEqual(db.usuario("123", "uid-1").mensajes, 1)
            db.cerrar()


class TestAntispam(unittest.TestCase):
    def test_espera_entre_usos(self):
        ahora = [100.0]
        limite = Limitador(3, reloj=lambda: ahora[0])
        self.assertTrue(limite.permitir("chat", "steve"))
        ahora[0] += 1
        self.assertFalse(limite.permitir("chat", "steve"))
        ahora[0] += 3
        self.assertTrue(limite.permitir("chat", "steve"))

    def test_cada_usuario_y_chat_por_separado(self):
        limite = Limitador(3, reloj=lambda: 100.0)
        self.assertTrue(limite.permitir("chat", "steve"))
        self.assertTrue(limite.permitir("chat", "alex"))
        self.assertTrue(limite.permitir("otro-chat", "steve"))
        self.assertFalse(limite.permitir("chat", "steve"))

    def test_limpia_entradas_viejas(self):
        ahora = [0.0]
        limite = Limitador(3, reloj=lambda: ahora[0])
        for i in range(1001):
            limite.permitir("chat", i)
        ahora[0] += 10
        limite.permitir("chat", "nuevo")
        self.assertEqual(len(limite._ultimo), 1)


class TestConfig(unittest.TestCase):
    def test_quita_comillas(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, ".env")
            with open(ruta, "w", encoding="utf-8") as archivo:
                archivo.write('#comentario\nPRUEBA_A="con comillas"\nPRUEBA_B=sin comillas\n')
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("PRUEBA_A", None)
                os.environ.pop("PRUEBA_B", None)
                cargar_env(ruta)
                self.assertEqual(os.environ["PRUEBA_A"], "con comillas")
                self.assertEqual(os.environ["PRUEBA_B"], "sin comillas")


if __name__ == "__main__":
    unittest.main()
