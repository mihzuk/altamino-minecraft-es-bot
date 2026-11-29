"""Pruebas de comandos, base de datos, anti-spam y config. No necesitan tener altamino instalado.

Ejecutar desde la raíz del proyecto:
    python -m unittest
"""

import asyncio
import io
import os
import re
import tempfile
import time
import unittest
from datetime import UTC
from types import SimpleNamespace
from unittest import mock

from bot import comandos, estilo, ranking, tarjetas, textos
from bot.antispam import Limitador
from bot.borrados import DURACION, MAX_LARGO, RegistroBorrados
from bot.config import cargar_env
from bot.db import BaseDeDatos
from bot.encuestas import GestorEncuestas, elegir_opcion, separar_encuesta
from bot.sorteos import leer_sorteo, resolver
from bot.tiempo import escribir_duracion, leer_duracion
from bot.trivia import PREGUNTAS, GestorTrivia, interpretar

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
        #si añado un comando y me olvido de ponerlo en la ayuda, esta prueba falla.
        #Cada comando tiene que salir en el menú o en los detalles de !ayuda <comando>
        detalles = "\n".join(textos.DETALLES_AYUDA.values())
        publica = "\n".join([textos.AYUDA, *textos.AYUDA_SECCIONES.values(), detalles])
        staff = "\n".join([textos.AYUDA_CON_STAFF, textos.AYUDA_STAFF])
        for nombre, cmd in comandos.COMANDOS.items():
            ayuda = staff if cmd.solo_staff else publica
            self.assertIn(textos.PREFIJO + nombre, ayuda, nombre)

    def test_ayuda_de_un_comando(self):
        respuesta = responder("!ayuda trivia")
        self.assertIn("𓏲 !trivia ── una pregunta de Minecraft", respuesta)
        self.assertIn("primer intento", respuesta)
        #con el ! delante y en mayúsculas también
        self.assertEqual(responder("!ayuda !TRIVIA"), respuesta)
        #un comando sin detalles enseña solo su línea
        self.assertEqual(responder("!ayuda dado"), "[C]𓏲 !dado ── tiro un dado con la patita")

    def test_la_ayuda_del_staff_solo_para_el_staff(self):
        self.assertEqual(responder("!ayuda sortear"), textos.AYUDA)
        self.assertIn("termina el sorteo ya", responder("!ayuda sortear", es_staff=True))

    def test_el_indice_lleva_a_cada_seccion(self):
        indice = responder("!ayuda")
        for clave in ("comunidad", "juegos", "eventos"):
            self.assertIn(f"!ayuda-{clave}", indice)
        #el staff ve además su sección
        self.assertNotIn("!ayuda-staff", indice)
        self.assertIn("!ayuda-staff", responder("!ayuda", es_staff=True))

    def test_cada_seccion_con_su_comando(self):
        juegos = responder("!ayuda-juegos")
        self.assertIn("[C]୨ ᴊ ᴜ ᴇ ɢ ᴏ ꜱ ୧", juegos)
        self.assertIn("[C]𓏲 !trivia ── una pregunta de Minecraft", juegos)
        self.assertNotIn("!reglas", juegos)
        #también con espacio
        self.assertEqual(responder("!ayuda juegos"), juegos)
        self.assertIn("!top-rep", responder("!ayuda-comunidad"))

    def test_la_seccion_del_staff_solo_para_el_staff(self):
        self.assertEqual(responder("!ayuda-staff"), textos.SOLO_STAFF)
        self.assertIn("!borrados", responder("!ayuda-staff", es_staff=True))
        self.assertEqual(responder("!ayuda staff"), textos.AYUDA)

    def test_ayuda_de_comandos_que_no_salen_en_el_menu(self):
        self.assertIn("!top-dia", responder("!ayuda top"))
        self.assertIn("Bigotes delante", responder("!ayuda top-mensajes"))

    def test_titulo_de_seccion_con_varias_palabras(self):
        self.assertEqual(estilo.titulo_seccion("Para todos"), "[C]୨ ᴘ ᴀ ʀ ᴀ   ᴛ ᴏ ᴅ ᴏ ꜱ ୧")


class TestEstilo(unittest.TestCase):
    def test_quitar_formato_solo_al_principio_de_linea(self):
        texto = "[CB]Título\n[I]cursiva\ntexto con [B] en medio"
        self.assertEqual(estilo.quitar_formato(texto), "Título\ncursiva\ntexto con [B] en medio")

    def test_versalitas_respeta_los_huecos_y_quita_tildes(self):
        self.assertEqual(estilo.versalitas("Ficha de {nombre}"), "ꜰɪᴄʜᴀ ᴅᴇ {nombre}")
        self.assertEqual(estilo.versalitas("Día"), "ᴅɪᴀ")

    def test_los_comandos_de_la_ayuda_se_pueden_escribir(self):
        #los comandos tienen que ir en letra normal, no en versalitas
        self.assertIn("!perfil", textos.AYUDA_SECCIONES["comunidad"])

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
        self.assertNotIn("!ayuda-staff", responder("!ayuda"))
        self.assertIn("!ayuda-staff", responder("!ayuda", es_staff=True))


class TestPerfil(unittest.TestCase):
    def test_perfil_propio(self):
        db = nueva_db(reloj=lambda: 1_700_000_000)
        db.registrar_mensaje("123", "uid-steve", "Steve")
        db.registrar_mensaje("123", "uid-steve", "Steve")
        respuesta = top("!perfil", db=db)
        self.assertIn("Steve", respuesta)
        self.assertIn("ᴍᴇɴꜱᴀᴊᴇꜱ — 2", respuesta)
        self.assertIn(time.strftime("%d/%m/%Y", time.localtime(1_700_000_000)), respuesta)

    def test_perfil_de_otro_por_mencion(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-alex", "Alex")
        respuesta = top("!perfil @Alex", db=db, menciones=["uid-alex"])
        self.assertIn("Alex", respuesta)

    def test_perfil_del_propio_bot(self):
        respuesta = top("!perfil @Bigotes", menciones=["uid-bot"], bot_id="uid-bot")
        self.assertEqual(respuesta, textos.PERFIL_YO)

    def test_perfil_con_datos_nativos(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-steve", "Steve")
        nativo = SimpleNamespace(level=7, reputation=1234567, nickname="Steve")
        respuesta = top("!perfil", db=db, perfil_nativo=nativo)
        self.assertIn("ɴɪᴠᴇʟ — 7", respuesta)
        self.assertIn("ʀᴇᴘᴜᴛᴀᴄɪᴏɴ — 1.234.567", respuesta)
        self.assertIn("ᴍᴇɴꜱᴀᴊᴇꜱ — 1", respuesta)

    def test_perfil_solo_con_datos_nativos(self):
        #alguien que Bigotes no ha visto escribir, pero AltAmino sí conoce
        nativo = SimpleNamespace(level=2, reputation=10, nickname="Nuevo")
        respuesta = top("!perfil", perfil_nativo=nativo)
        self.assertIn("Nuevo", respuesta)
        self.assertNotIn("ᴍᴇɴꜱᴀᴊᴇꜱ", respuesta)

    def test_perfil_desconocido(self):
        self.assertEqual(top("!perfil"), textos.PERFIL_DESCONOCIDO)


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


class TestBorrados(unittest.TestCase):
    def test_recupera_el_mensaje_borrado(self):
        registro = RegistroBorrados(reloj=lambda: 1000)
        registro.guardar("chat", "m1", "Alex", "un insulto")
        self.assertTrue(registro.marcar_borrado("chat", "m1", por_moderacion=False))
        borrado = registro.ultimos("chat", 5)[0]
        self.assertEqual((borrado.autor, borrado.texto), ("Alex", "un insulto"))

    def test_mensaje_que_no_vio(self):
        registro = RegistroBorrados()
        self.assertFalse(registro.marcar_borrado("chat", "m-desconocido", por_moderacion=False))
        self.assertEqual(registro.ultimos("chat", 5), [])

    def test_se_olvida_pasada_una_hora(self):
        ahora = [1000]
        registro = RegistroBorrados(reloj=lambda: ahora[0])
        registro.guardar("chat", "m1", "Alex", "hola")
        registro.marcar_borrado("chat", "m1", por_moderacion=False)
        registro.guardar("chat", "m2", "Alex", "adiós")
        ahora[0] += DURACION + 1
        self.assertEqual(registro.ultimos("chat", 5), [])
        #y el mensaje sin borrar tampoco se puede recuperar ya
        self.assertFalse(registro.marcar_borrado("chat", "m2", por_moderacion=False))

    def test_corta_los_textos_largos(self):
        registro = RegistroBorrados()
        registro.guardar("chat", "m1", "Alex", "x" * 500)
        registro.marcar_borrado("chat", "m1", por_moderacion=True)
        self.assertEqual(len(registro.ultimos("chat", 1)[0].texto), MAX_LARGO + 1)

    def test_comando_solo_para_staff(self):
        self.assertEqual(responder("!borrados"), textos.SOLO_STAFF)

    def test_comando_sin_borrados(self):
        respuesta = top("!borrados", es_staff=True, borrados=RegistroBorrados(), chat_id="c")
        self.assertEqual(respuesta, textos.BORRADOS_VACIO)

    def test_comando_con_borrados(self):
        registro = RegistroBorrados()
        registro.guardar("c", "m1", "Alex", "spam")
        registro.marcar_borrado("c", "m1", por_moderacion=True)
        respuesta = top("!borrados", es_staff=True, borrados=registro, chat_id="c")
        self.assertIn("Alex" + textos.MARCA_MODERACION + " — spam", respuesta)

    def test_encuentra_los_borrados_en_el_historial(self):
        #AltAmino no avisa: el mensaje borrado sale en el historial con tipo 100 y sin texto
        registro = RegistroBorrados()
        registro.guardar("c", "m1", "Alex", "algo feo")
        registro.guardar("c", "m2", "Steve", "hola")
        registro.guardar("c", "m3", "Caro", "spam")
        sub = SubClientRanking()
        sub.historial = [
            {"messageId": "m1", "type": 100, "content": None},
            {"messageId": "m2", "type": 0, "content": "hola"},
            {"messageId": "m3", "type": 119, "content": None},
            {"messageId": "m-viejo", "type": 100, "content": None},
        ]
        respuesta = top("!borrados", es_staff=True, borrados=registro, chat_id="c", sub_client=sub)
        self.assertIn("/chat/thread/c/message", sub.rutas[0])
        self.assertIn("Alex — algo feo", respuesta)
        self.assertIn("Caro" + textos.MARCA_MODERACION + " — spam", respuesta)
        self.assertNotIn("Steve", respuesta)

    def test_si_falla_el_historial_ensena_lo_que_tenga(self):
        registro = RegistroBorrados()
        registro.guardar("c", "m1", "Alex", "spam")
        registro.marcar_borrado("c", "m1", por_moderacion=False)
        respuesta = top("!borrados", es_staff=True, borrados=registro, chat_id="c",
                        sub_client=SubClientRanking(falla=True))
        self.assertIn("Alex — spam", respuesta)


class TestTrivia(unittest.TestCase):
    def test_una_partida_por_chat(self):
        gestor = GestorTrivia()
        self.assertIsNotNone(gestor.empezar("c"))
        self.assertIsNone(gestor.empezar("c"))
        self.assertIsNotNone(gestor.empezar("otro"))

    def test_solo_vale_el_primer_intento(self):
        gestor = GestorTrivia()
        partida = gestor.empezar("c")
        mala = next(letra for letra in "abcd" if letra != partida.letra_correcta)
        self.assertFalse(gestor.responder("c", "u1", mala))
        #el mismo usuario ya no puede volver a probar
        self.assertIsNone(gestor.responder("c", "u1", partida.letra_correcta))
        self.assertTrue(gestor.responder("c", "u2", partida.letra_correcta.upper() + ")"))
        self.assertIsNone(gestor.activa("c"))

    def test_lo_que_no_es_una_letra_no_cuenta(self):
        gestor = GestorTrivia()
        gestor.empezar("c")
        self.assertIsNone(gestor.responder("c", "u1", "hola"))
        self.assertIsNone(gestor.responder("sin-partida", "u1", "a"))

    def test_formas_de_responder(self):
        opciones = ["Te ataca", "Huye", "El creeper", "Con huesos"]
        casos = {
            "a": 0, "A": 0, "a)": 0, "A.": 0, "(b)": 1, "c:": 2, "opción d": 3, "Opcion D": 3,
            "a) te ataca": 0, "te ataca": 0, "TE ATACA": 0, "Te ataca!!": 0,
            "huye": 1, "creeper": 2, "el creeper": 2, "huesos": 3, "con huesos": 3,
        }
        for texto, esperado in casos.items():
            self.assertEqual(interpretar(texto, opciones), esperado, texto)

    def test_lo_que_no_es_respuesta_no_gasta_el_intento(self):
        opciones = ["Te ataca", "Huye", "El creeper", "Con huesos"]
        for texto in ["a ver", "jajaja", "el", "", None, "abc", "creo que la a"]:
            self.assertIsNone(interpretar(texto, opciones), texto)

    def test_tildes_en_la_respuesta(self):
        self.assertEqual(interpretar("campos de champinones", ["En los campos de champiñones"]), 0)
        for texto in ("piedra base", "bedrock", "la piedra base (bedrock)", "Bedrock"):
            self.assertEqual(interpretar(texto, ["La piedra base (bedrock)"]), 0, texto)

    def test_terminar_por_tiempo(self):
        gestor = GestorTrivia()
        partida = gestor.empezar("c")
        self.assertTrue(gestor.terminar("c", partida))
        self.assertFalse(gestor.terminar("c", partida))

    def test_las_preguntas_estan_bien_hechas(self):
        for pregunta, correcta, incorrectas in PREGUNTAS:
            self.assertEqual(len(incorrectas), 3, pregunta)
            self.assertNotIn(correcta, incorrectas, pregunta)

    def test_comando_trivia(self):
        gestor = GestorTrivia()
        respuesta = responder("!trivia", trivia=gestor, chat_id="c")
        self.assertIn(gestor.activa("c").pregunta, respuesta)
        self.assertEqual(responder("!trivia", trivia=gestor, chat_id="c"), textos.TRIVIA_EN_MARCHA)

    def test_aciertos_en_la_base_de_datos_y_el_perfil(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-steve", "Steve")
        self.assertEqual(db.sumar_acierto_trivia("123", "uid-steve", "Steve"), 1)
        self.assertEqual(db.sumar_acierto_trivia("123", "uid-steve", "Steve"), 2)
        self.assertIn("ᴀᴄɪᴇʀᴛᴏꜱ ᴇɴ ʟᴀ ᴛʀɪᴠɪᴀ — 2", top("!perfil", db=db))


class RespuestaFalsa:
    def __init__(self, datos):
        self._datos = datos

    async def json(self):
        return self._datos


class SubClientRanking:
    """Imita al servidor de AltAmino respondiendo al ranking y al historial de un chat."""

    def __init__(self, usuarios=None, falla=False):
        self.rutas = []
        self.req = self
        self._usuarios = usuarios or []
        self._falla = falla
        self.historial = []

    async def make_async_request(self, metodo, ruta):
        self.rutas.append(ruta)
        if self._falla:
            raise ConnectionError("502")
        if "/message" in ruta:
            return RespuestaFalsa({"messageList": self.historial})
        return RespuestaFalsa({"userProfileList": self._usuarios})


def top(texto, **datos):
    return asyncio.run(responder(texto, **datos))


class TestTop(unittest.TestCase):
    def setUp(self):
        ranking.olvidar()

    def test_ranking_nativo_de_reputacion(self):
        sub = SubClientRanking([
            {"nickname": "Annn", "reputation": 11.98, "level": 3},
            {"nickname": None, "reputation": 5.68, "level": 2},
        ])
        respuesta = top("!top", sub_client=sub)
        self.assertIn("rankingType=3", sub.rutas[0])
        self.assertIn("[B]◦ 1. Annn — 12 de reputación · nivel 3", respuesta)
        #sin nick sale el nombre por defecto
        self.assertIn("2. " + textos.NOMBRE_POR_DEFECTO + " — 6 de reputación", respuesta)

    def test_ranking_nativo_del_dia_y_de_la_semana(self):
        casos = (("!top dia", 1), ("!top día", 1), ("!top hoy", 1), ("!top semana", 2),
                 ("!top SEMANA", 2), ("!top-actividad", 2), ("!top-dia", 1), ("!top-rep", 3),
                 ("!top-check", 4), ("!top-quiz", 5))
        for palabra, tipo in casos:
            #sin la memoria de un minuto, para que cada caso pregunte de verdad
            ranking.olvidar()
            sub = SubClientRanking([{"nickname": "Alex", "reputation": 1, "level": 1}])
            top(palabra, sub_client=sub)
            self.assertIn(f"rankingType={tipo}", sub.rutas[0], palabra)

    def test_en_el_dia_y_la_semana_solo_sale_el_nivel(self):
        sub = SubClientRanking([{"nickname": "Alex", "reputation": 50, "level": 4}])
        respuesta = top("!top semana", sub_client=sub)
        self.assertIn("1. Alex — nivel 4", respuesta)
        self.assertNotIn("reputación ·", respuesta)

    def test_nicks_con_saltos_de_linea_o_muy_largos(self):
        sub = SubClientRanking([
            {"nickname": "\nᰨ  🖤\n  Chubi  ", "reputation": 6, "level": 2},
            {"nickname": "x" * 80, "reputation": 1, "level": 1},
        ])
        respuesta = top("!top", sub_client=sub)
        self.assertIn("[B]◦ 1. ᰨ 🖤 Chubi — 6 de reputación", respuesta)
        self.assertIn("x" * 30 + "…", respuesta)
        self.assertNotIn("x" * 31, respuesta)

    def test_ranking_de_check_in(self):
        sub = SubClientRanking([{"nickname": "caro", "reputation": 5, "level": 2,
                                 "consecutiveCheckInDays": 12}])
        self.assertIn("caro — 12 días seguidos · nivel 2", top("!top-check", sub_client=sub))

    def test_ranking_de_quizzes_vacio(self):
        self.assertEqual(top("!top-quiz", sub_client=SubClientRanking([])), textos.TOP_VACIO)

    def test_el_ranking_se_recuerda_un_minuto(self):
        sub = SubClientRanking([{"nickname": "Alex", "reputation": 1, "level": 1}])
        top("!top-rep", sub_client=sub)
        top("!top", sub_client=sub)
        self.assertEqual(len(sub.rutas), 1)

    def test_si_altamino_falla(self):
        self.assertEqual(top("!top", sub_client=SubClientRanking(falla=True)), textos.TOP_ERROR)

    def test_ranking_de_trivia_y_mensajes(self):
        db = nueva_db()
        for _ in range(3):
            db.registrar_mensaje("123", "uid-alex", "Alex")
        db.registrar_mensaje("123", "uid-steve", "Steve")
        db.sumar_acierto_trivia("123", "uid-steve", "Steve")
        mensajes = top("!top mensajes", db=db)
        self.assertLess(mensajes.index("Alex — 3 mensajes"), mensajes.index("Steve — 1 mensajes"))
        trivia = top("!top trivia", db=db)
        self.assertIn("1. Steve — 1 aciertos", trivia)
        #quien no tiene aciertos no aparece
        self.assertNotIn("Alex", trivia)

    def test_ranking_vacio(self):
        self.assertEqual(top("!top trivia"), textos.TOP_VACIO)

    def test_tipo_desconocido(self):
        self.assertEqual(top("!top patatas"), textos.TOP_AYUDA)

    def test_solo_los_tres_primeros_en_negrita(self):
        db = nueva_db()
        for i in range(5):
            for _ in range(5 - i):
                db.registrar_mensaje("123", f"uid-{i}", f"Jugador{i}")
        respuesta = top("!top mensajes", db=db)
        self.assertIn("[B]◦ 3. Jugador2", respuesta)
        self.assertIn("\n◦ 4. Jugador3", respuesta)

    def test_la_columna_de_la_base_de_datos_no_viene_de_fuera(self):
        with self.assertRaises(ValueError):
            nueva_db().mejores("123", "nickname; DROP TABLE usuarios", 10)


class TestEncuestas(unittest.TestCase):
    def preparar(self):
        self.gestor = GestorEncuestas()
        self.db = nueva_db()

    def r(self, texto, autor="u1", staff=False):
        return responder(texto, autor_id=autor, es_staff=staff, chat_id="c", encuestas=self.gestor,
                         db=self.db)

    def test_separar_la_pregunta_y_las_opciones(self):
        self.assertEqual(separar_encuesta("¿Mejor bioma? / Jungla /Desierto"),
                         ("¿Mejor bioma?", ["Jungla", "Desierto"]))
        for malo in ["sin barras", "¿Pregunta? / solo una", "/ a / b", "P / a / / b",
                     "P / a / A", "P / " + " / ".join(str(i) for i in range(7))]:
            self.assertIsNone(separar_encuesta(malo), malo)

    def test_elegir_por_numero_o_por_texto(self):
        opciones = ["Jungla", "Desierto", "Campos de champiñones"]
        casos = {"1": 0, "2": 1, "desierto": 1, "DESIERTO": 1, "campos de champinones": 2,
                 "0": None, "4": None, "nieve": None, "": None}
        for texto, esperado in casos.items():
            self.assertEqual(elegir_opcion(texto, opciones), esperado, texto)

    def test_crear_votar_y_resultados(self):
        self.preparar()
        self.assertIn("¿Mejor bioma?", self.r("!encuesta ¿Mejor bioma? / Jungla / Desierto"))
        self.assertEqual(self.r("!votar 2", "u1"), textos.VOTO_APUNTADO.format(opcion="Desierto"))
        self.r("!votar desierto", "u2")
        self.r("!votar 1", "u3")
        #cambiar de voto: u3 pasa de Jungla a Desierto
        self.r("!votar 2", "u3")
        self.assertEqual(self.gestor.activa("c").recuento(), [0, 3])
        resultados = self.r("!resultados")
        self.assertIn("▰▰▰▰▰▰▰▰ Desierto · 3 (100 %)", resultados)
        self.assertIn("▱▱▱▱▱▱▱▱ Jungla · 0 (0 %)", resultados)

    def test_una_encuesta_por_chat(self):
        self.preparar()
        self.r("!encuesta P / a / b")
        self.assertEqual(self.r("!encuesta Otra / c / d"), textos.ENCUESTA_EN_MARCHA)

    def test_formato_incorrecto_explica_como_hacerla(self):
        self.preparar()
        self.assertEqual(self.r("!encuesta sin opciones"), textos.ENCUESTA_FORMATO)

    def test_votar_sin_encuesta_o_opcion_que_no_existe(self):
        self.preparar()
        self.assertEqual(self.r("!votar 1"), textos.ENCUESTA_NINGUNA)
        self.r("!encuesta P / a / b")
        self.assertEqual(self.r("!votar 5"), textos.VOTO_NO_VALIDO.format(maximo=2))

    def test_cerrar_solo_el_autor_o_el_staff(self):
        self.preparar()
        self.r("!encuesta P / a / b", autor="creador")
        self.assertEqual(self.r("!cerrar", autor="otro"), textos.CERRAR_SIN_PERMISO)
        self.assertIn("ʀᴇꜱᴜʟᴛᴀᴅᴏ ꜰɪɴᴀʟ", self.r("!cerrar", autor="lider", staff=True))
        self.assertIsNone(self.gestor.activa("c"))
        #y el creador también puede
        self.r("!encuesta P / a / b", autor="creador")
        self.assertIn("ʀᴇꜱᴜʟᴛᴀᴅᴏ ꜰɪɴᴀʟ", self.r("!cerrar", autor="creador"))

    def test_la_ganadora_en_negrita_al_cerrar(self):
        self.preparar()
        self.r("!encuesta P / Jungla / Desierto")
        self.r("!votar 1", "u1")
        final = self.r("!cerrar")
        self.assertIn("[B]▰▰▰▰▰▰▰▰ Jungla", final)
        self.assertNotIn("[B]▱", final)

    def test_sin_votos(self):
        self.preparar()
        self.r("!encuesta P / a / b")
        self.assertIn("0 votos", self.r("!cerrar"))


class TestTiempo(unittest.TestCase):
    def test_leer_duracion(self):
        casos = {"30m": 1800, "2h": 7200, "1d": 86400, "1h30m": 5400, "90s": 90, "1H": 3600,
                 "7d": 604800, "8d": None, "30s": None, "abc": None, "30": None, "m": None,
                 "": None, None: None, "1h 30m": None}
        for texto, esperado in casos.items():
            self.assertEqual(leer_duracion(texto), esperado, texto)

    def test_escribir_duracion(self):
        self.assertEqual(escribir_duracion(5400), "1 h 30 min")
        self.assertEqual(escribir_duracion(90000), "1 d 1 h")
        self.assertEqual(escribir_duracion(30), "1 min")
        self.assertEqual(escribir_duracion(3600), "1 h")
        self.assertEqual(escribir_duracion(86400), "1 d")
        self.assertEqual(escribir_duracion(-5), "0 min")


class TestSorteos(unittest.TestCase):
    def preparar(self):
        self.db = nueva_db()

    def r(self, texto, autor="uid-1", nick="Alex", staff=False):
        return responder(texto, autor_id=autor, autor_nick=nick, es_staff=staff, chat_id="c",
                         db=self.db)

    def test_leer_el_comando(self):
        pedido = leer_sorteo(["30m", "Un", "rango", "especial"])
        self.assertEqual((pedido.segundos, pedido.ganadores, pedido.premio), (1800, 1, "Un rango especial"))
        pedido = leer_sorteo(["2h", "3", "Tres", "rangos"])
        self.assertEqual((pedido.ganadores, pedido.premio), (3, "Tres rangos"))
        #un número solo es el premio, no los ganadores
        self.assertEqual(leer_sorteo(["1h", "100"]).premio, "100")
        for malo in [[], ["30m"], ["mucho", "premio"], ["1h", "0", "premio"], ["1h", "11", "premio"]]:
            self.assertIsNone(leer_sorteo(malo), malo)

    def test_solo_el_staff_abre_sorteos(self):
        self.preparar()
        self.assertEqual(self.r("!sorteo 30m Un rango"), textos.SOLO_STAFF)
        self.assertIn("Un rango", self.r("!sorteo 30m Un rango", staff=True))
        self.assertEqual(self.r("!sorteo 1h Otro", staff=True), textos.SORTEO_EN_MARCHA)

    def test_sin_nada_explica_o_muestra_el_estado(self):
        self.preparar()
        self.assertEqual(self.r("!sorteo"), textos.SORTEO_NINGUNO)
        self.assertEqual(self.r("!sorteo", staff=True), textos.SORTEO_FORMATO)
        self.r("!sorteo 30m Un rango", staff=True)
        self.r("!participar", autor="uid-2")
        estado = self.r("!sorteo")
        self.assertIn("ᴘᴀʀᴛɪᴄɪᴘᴀɴᴛᴇꜱ — 1", estado)
        self.assertIn("Un rango", estado)

    def test_participar_una_vez(self):
        self.preparar()
        self.assertEqual(self.r("!participar"), textos.SORTEO_NINGUNO)
        self.r("!sorteo 30m Un rango", staff=True)
        self.assertEqual(self.r("!participar", autor="uid-2"), textos.PARTICIPAR_OK.format(total=1))
        self.assertEqual(self.r("!participar", autor="uid-2"), textos.PARTICIPAR_YA.format(total=1))
        self.assertEqual(self.r("!participar", autor="uid-3"), textos.PARTICIPAR_OK.format(total=2))

    def test_sortear_menciona_a_los_ganadores(self):
        self.preparar()
        self.r("!sorteo 30m 2 Dos rangos", staff=True)
        for i in range(5):
            self.r("!participar", autor=f"uid-{i}", nick=f"Jugador{i}")
        respuesta = self.r("!sortear", staff=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertEqual(len(respuesta.menciones), 2)
        self.assertEqual(len(set(respuesta.menciones)), 2)
        for uid in respuesta.menciones:
            self.assertIn("@Jugador" + uid[-1], respuesta.texto)
        #ya no hay sorteo abierto
        self.assertEqual(self.r("!participar"), textos.SORTEO_NINGUNO)

    def test_sortear_es_solo_para_el_staff(self):
        self.preparar()
        self.r("!sorteo 30m Un rango", staff=True)
        self.assertEqual(self.r("!sortear"), textos.SOLO_STAFF)

    def test_sin_participantes(self):
        self.preparar()
        self.r("!sorteo 30m Un rango", staff=True)
        respuesta = self.r("!sortear", staff=True)
        self.assertEqual(respuesta.menciones, [])
        self.assertIn("Nadie se apuntó", respuesta.texto)

    def test_no_se_sortea_dos_veces(self):
        self.preparar()
        sorteo = self.db.crear_sorteo("123", "c", "Premio", "uid-1", 1, 0)
        self.db.participar(sorteo.id, "uid-2", "Alex")
        self.assertIsNotNone(resolver(self.db, sorteo))
        self.assertIsNone(resolver(self.db, sorteo))

    def test_los_sorteos_sobreviven_a_un_reinicio(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "bot.db")
            db = BaseDeDatos(ruta)
            sorteo = db.crear_sorteo("123", "c", "Premio", "uid-1", 1, 999)
            db.participar(sorteo.id, "uid-2", "Alex")
            db.cerrar()
            db = BaseDeDatos(ruta)
            self.assertEqual(db.sorteo_abierto("123", "c").premio, "Premio")
            self.assertEqual(db.participantes(sorteo.id), [("uid-2", "Alex")])
            self.assertEqual([s.id for s in db.sorteos_vencidos(1000)], [sorteo.id])
            db.cerrar()


class TestRecordatorios(unittest.TestCase):
    def preparar(self):
        self.db = nueva_db()

    def r(self, texto, autor="uid-1"):
        return responder(texto, autor_id=autor, autor_nick="Alex", chat_id="c", db=self.db)

    def test_pedir_un_recordatorio(self):
        self.preparar()
        self.assertEqual(self.r("!recordar 30m regar el trigo"), textos.RECORDAR_OK.format(cuando="30 min"))
        pendiente = self.db.recordatorios_pendientes("123", "uid-1")[0]
        self.assertEqual((pendiente.texto, pendiente.chat_id), ("regar el trigo", "c"))
        self.assertAlmostEqual(pendiente.cuando, time.time() + 1800, delta=5)

    def test_formato_incorrecto(self):
        self.preparar()
        for malo in ["!recordar", "!recordar 30m", "!recordar mañana regar", "!recordar 10s algo",
                     "!recordar 8d algo", "!recordar 1h " + "x" * 151]:
            self.assertEqual(self.r(malo), textos.RECORDAR_FORMATO, malo)

    def test_como_mucho_cinco(self):
        self.preparar()
        for i in range(5):
            self.r(f"!recordar {i + 1}m cosa {i}")
        self.assertEqual(self.r("!recordar 1h otra"), textos.RECORDAR_LIMITE.format(maximo=5))
        #los de otra persona no cuentan
        self.assertEqual(self.r("!recordar 1h otra", autor="uid-2"), textos.RECORDAR_OK.format(cuando="1 h"))

    def test_ver_y_olvidar(self):
        self.preparar()
        self.assertEqual(self.r("!recordatorios"), textos.RECORDATORIOS_VACIO)
        self.r("!recordar 2h segundo")
        self.r("!recordar 30m primero")
        lista = self.r("!recordatorios")
        #ordenados del más próximo al más lejano
        self.assertLess(lista.index("1. primero"), lista.index("2. segundo"))
        self.assertEqual(self.r("!olvidar 1"), textos.OLVIDAR_OK.format(texto="primero"))
        self.assertEqual([x.texto for x in self.db.recordatorios_pendientes("123", "uid-1")], ["segundo"])
        for malo in ["!olvidar", "!olvidar 0", "!olvidar 5", "!olvidar uno"]:
            self.assertEqual(self.r(malo), textos.OLVIDAR_NO, malo)

    def test_nadie_borra_los_de_otro(self):
        self.preparar()
        recordatorio = self.db.crear_recordatorio("123", "c", "uid-1", "Alex", "algo", 999)
        self.assertFalse(self.db.borrar_recordatorio(recordatorio.id, "uid-2"))
        self.assertTrue(self.db.borrar_recordatorio(recordatorio.id, "uid-1"))

    def test_no_se_manda_dos_veces(self):
        self.preparar()
        recordatorio = self.db.crear_recordatorio("123", "c", "uid-1", "Alex", "algo", 0)
        self.assertEqual([x.id for x in self.db.recordatorios_vencidos(10)], [recordatorio.id])
        self.assertTrue(self.db.marcar_recordatorio_enviado(recordatorio.id))
        self.assertFalse(self.db.marcar_recordatorio_enviado(recordatorio.id))
        self.assertEqual(self.db.recordatorios_vencidos(10), [])

    def test_el_aviso_menciona(self):
        self.preparar()
        recordatorio = self.db.crear_recordatorio("123", "c", "uid-1", "Alex", "regar el trigo", 0)
        aviso = comandos.aviso_recordatorio(recordatorio)
        self.assertEqual(aviso.menciones, ["uid-1"])
        self.assertIn("@Alex", aviso.texto)
        self.assertIn("[CB]regar el trigo", aviso.texto)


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


class TestTarjetas(unittest.TestCase):
    def test_tarjeta_de_perfil(self):
        datos = tarjetas.DatosPerfil("Alex", foto_de_prueba(), 12, [("reputación", "4.380"),
                                     ("mensajes", "57"), ("trivia", "3")], "Le conozco desde el 29/11/2026")
        imagen = abrir(tarjetas.tarjeta_perfil(datos, logo=foto_de_prueba()))
        self.assertEqual((imagen.format, imagen.size), ("JPEG", (800, 496)))

    def test_fotos_que_faltan_rotas_o_animadas(self):
        for foto in (None, b"esto no es una imagen", foto_de_prueba("GIF", fotogramas=3)):
            datos = tarjetas.DatosPerfil("Alex", foto, None, [], None)
            self.assertEqual(abrir(tarjetas.tarjeta_perfil(datos, logo=foto)).size, (800, 496))

    def test_tarjeta_del_ranking_crece_con_las_filas(self):
        filas = [tarjetas.FilaTop(f"Jugador{i}", str(10 - i), "rep") for i in range(3)]
        tres = abrir(tarjetas.tarjeta_top("Top", "Reputación", filas))
        diez = abrir(tarjetas.tarjeta_top("Top", "Reputación", filas * 3 + filas[:1]))
        self.assertEqual(tres.width, 800)
        self.assertGreater(diez.height, tres.height)

    def test_tarjeta_con_fondo_de_perfil(self):
        con = tarjetas.DatosPerfil("Alex", None, 3, [("reputación", "1")], "x", fondo=foto_de_prueba())
        sin = tarjetas.DatosPerfil("Alex", None, 3, [("reputación", "1")], "x")
        imagen_con, imagen_sin = abrir(tarjetas.tarjeta_perfil(con)), abrir(tarjetas.tarjeta_perfil(sin))
        self.assertEqual(imagen_con.size, (800, 496))
        #arriba a la izquierda: con fondo no es el cielo azul
        self.assertNotEqual(imagen_con.getpixel((5, 5)), imagen_sin.getpixel((5, 5)))
        #un fondo roto no rompe la tarjeta: sale el cielo
        roto = tarjetas.DatosPerfil("Alex", None, 3, [], "x", fondo=b"basura")
        self.assertEqual(abrir(tarjetas.tarjeta_perfil(roto)).getpixel((5, 5)), imagen_sin.getpixel((5, 5)))

    def test_de_donde_sale_el_fondo(self):
        con_fondo = SimpleNamespace(extensions={"style": {"backgroundMediaList": [[100, "https://f/fondo.png"]]}},
                                    media_list=[[100, "https://f/galeria.png"]])
        solo_galeria = SimpleNamespace(extensions={"style": {"backgroundMediaList": None}},
                                       media_list=[[None], [100, "https://f/galeria.png", None]])
        nada = SimpleNamespace(extensions=None, media_list=None)
        self.assertEqual(comandos.fondo_de_perfil(con_fondo), "https://f/fondo.png")
        self.assertEqual(comandos.fondo_de_perfil(solo_galeria), "https://f/galeria.png")
        self.assertIsNone(comandos.fondo_de_perfil(nada))
        self.assertIsNone(comandos.fondo_de_perfil(None))

    def test_nombres_que_se_pueden_dibujar(self):
        casos = {"𝑀𝒶𝓇𝒾𝒾𝓂𝒾𝒶𝓊𝓋✨": "Mariimiauv", "León ‼️": "León !!", "  Steve  ": "Steve",
                 "🖤🖤": "aventurero", None: "aventurero", "Ñandú": "Ñandú"}
        for nombre, esperado in casos.items():
            self.assertEqual(tarjetas.nombre_dibujable(nombre), esperado, nombre)

    def test_perfil_responde_con_tarjeta(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-steve", "Steve")
        nativo = SimpleNamespace(level=7, reputation=12.4, nickname="Steve", icon="https://x/f.png")
        with mock.patch("bot.comandos.descargar_varias", sin_fotos):
            respuesta = top("!perfil", db=db, perfil_nativo=nativo, tarjetas=True)
            #!perfil texto: la versión escrita aunque las tarjetas estén activadas
            texto = top("!perfil texto", db=db, perfil_nativo=nativo, tarjetas=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertEqual(abrir(respuesta.imagen).format, "JPEG")
        self.assertIn("ᴍᴇɴꜱᴀᴊᴇꜱ — 1", respuesta.respaldo)
        self.assertIsInstance(texto, str)

    def test_top_responde_con_tarjeta(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-steve", "Steve")
        with mock.patch("bot.comandos.descargar_varias", sin_fotos):
            respuesta = top("!top mensajes", db=db, tarjetas=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertEqual(abrir(respuesta.imagen).width, 800)
        self.assertIn("Steve — 1 mensajes", respuesta.respaldo)


class TestFotos(unittest.TestCase):
    def test_no_se_descarga_dos_veces_a_la_vez(self):
        from bot import fotos
        llamadas = []

        async def descarga_lenta(url):
            llamadas.append(url)
            await asyncio.sleep(0.01)
            return b"foto"

        async def probar():
            fotos._memoria.clear()
            with mock.patch("bot.fotos._descargar", descarga_lenta):
                #se empieza por adelantado y, mientras, la pide un comando
                fotos.precargar("https://ejemplo/a.png")
                resultado = await fotos.descargar_foto("https://ejemplo/a.png")
            return resultado

        self.assertEqual(asyncio.run(probar()), b"foto")
        self.assertEqual(llamadas, ["https://ejemplo/a.png"])

    def test_enlaces_que_no_valen(self):
        from bot import fotos
        self.assertIsNone(asyncio.run(fotos.descargar_foto(None)))
        self.assertIsNone(asyncio.run(fotos.descargar_foto("ftp://raro")))


def miembro(uid, hace_horas=1.0, nick=None):
    from datetime import datetime
    momento = datetime.fromtimestamp(1_800_000_000 - hace_horas * 3600, tz=UTC)
    return {"uid": uid, "nickname": nick or uid, "createdTime": momento.strftime("%Y-%m-%dT%H:%M:%SZ")}


class TestBienvenidaMuro(unittest.TestCase):
    AHORA = 1_800_000_000

    def test_la_primera_vez_no_saluda_a_nadie(self):
        from bot.bienvenidas import a_quien_saludar
        db = nueva_db()
        self.assertEqual(a_quien_saludar(db, "302", [miembro("a"), miembro("b")], "bot", self.AHORA), [])
        self.assertTrue(db.comunidad_vista("302"))

    def test_saluda_a_los_nuevos_en_orden_de_llegada(self):
        from bot.bienvenidas import a_quien_saludar
        db = nueva_db()
        a_quien_saludar(db, "302", [miembro("viejo")], "bot", self.AHORA)
        #la lista viene del más nuevo al más antiguo
        lista = [miembro("c", 0.1), miembro("b", 0.5), miembro("viejo", 30)]
        self.assertEqual(a_quien_saludar(db, "302", lista, "bot", self.AHORA), [("b", "b"), ("c", "c")])
        #y no se repite
        self.assertEqual(a_quien_saludar(db, "302", lista, "bot", self.AHORA), [])

    def test_no_saluda_a_antiguos_ni_al_bot(self):
        from bot.bienvenidas import a_quien_saludar
        db = nueva_db()
        a_quien_saludar(db, "302", [], "bot", self.AHORA)
        db.marcar_miembros_vistos("302", ["alguien"])
        lista = [miembro("bot", 0.1), miembro("antiguo", 24 * 5), miembro("nuevo", 1)]
        self.assertEqual(a_quien_saludar(db, "302", lista, "bot", self.AHORA), [("nuevo", "nuevo")])

    def test_como_mucho_diez_por_vuelta(self):
        from bot.bienvenidas import MAX_POR_VUELTA, a_quien_saludar
        db = nueva_db()
        db.marcar_miembros_vistos("302", ["alguien"])
        lista = [miembro(f"m{i}", i * 0.01) for i in range(15)]
        self.assertEqual(len(a_quien_saludar(db, "302", lista, "bot", self.AHORA)), MAX_POR_VUELTA)

    def test_cada_comunidad_por_separado(self):
        db = nueva_db()
        db.marcar_miembros_vistos("302", ["a"])
        self.assertTrue(db.comunidad_vista("302"))
        self.assertFalse(db.comunidad_vista("150"))
        self.assertEqual(db.miembros_no_vistos("150", ["a"]), {"a"})


class TestGracias(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        ranking.olvidar()

    def g(self, para, autor="uid-1", nick="Alex", comando="gracias"):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, bot_id="uid-bot",
                       menciones=[para] if para else [])
        return asyncio.run(comandos.responder(f"!{comando} @x", ctx))

    def test_dar_las_gracias(self):
        self.db.registrar_mensaje("123", "uid-2", "Steve")
        self.assertEqual(self.g("uid-2"), textos.GRACIAS_OK.format(
            de="Alex", para="Steve", total=1, puntos="punto"))
        self.assertEqual(self.g("uid-2", autor="uid-3", nick="Zombi"), textos.GRACIAS_OK.format(
            de="Zombi", para="Steve", total=2, puntos="puntos"))
        self.assertEqual(self.db.usuario("123", "uid-2").gracias, 2)

    def test_rep_es_lo_mismo(self):
        self.assertIn("1 punto", self.g("uid-2", comando="rep"))

    def test_no_vale_a_uno_mismo_ni_al_bot_ni_sin_mencion(self):
        self.assertEqual(self.g(None), textos.GRACIAS_FORMATO)
        self.assertEqual(self.g("uid-1"), textos.GRACIAS_A_TI_MISMO)
        self.assertEqual(self.g("uid-bot"), textos.GRACIAS_AL_BOT)
        self.assertIsNone(self.db.usuario("123", "uid-1"))

    def test_una_vez_al_dia_por_persona_y_tres_en_total(self):
        self.g("uid-2")
        self.assertEqual(self.g("uid-2"), textos.GRACIAS_REPETIDAS)
        self.g("uid-3")
        self.g("uid-4")
        self.assertEqual(self.g("uid-5"), textos.GRACIAS_LIMITE.format(maximo=3))
        self.assertEqual(self.db.usuario("123", "uid-2").gracias, 1)
        self.assertIsNone(self.db.usuario("123", "uid-5"))

    def test_quien_no_ha_escrito_aun_no_cuenta_mensajes(self):
        self.g("uid-2")
        usuario = self.db.usuario("123", "uid-2")
        self.assertEqual((usuario.mensajes, usuario.gracias), (0, 1))
        #y cuando escriba, conserva sus gracias
        self.db.registrar_mensaje("123", "uid-2", "Steve")
        self.assertEqual(self.db.usuario("123", "uid-2").gracias, 1)

    def test_top_gracias(self):
        self.db.registrar_mensaje("123", "uid-2", "Steve")
        self.db.registrar_mensaje("123", "uid-3", "Zombi")
        self.g("uid-2")
        self.g("uid-2", autor="uid-9")
        self.g("uid-3")
        texto = asyncio.run(comandos.responder("!top-gracias", contexto(db=self.db)))
        self.assertLess(texto.index("Steve"), texto.index("Zombi"))
        self.assertIn("2 gracias", texto)


class TestCumpleanos(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()

    def r(self, texto, autor="uid-1", nick="Alex"):
        return responder(texto, autor_id=autor, autor_nick=nick, chat_id="c", db=self.db)

    def test_leer_fechas(self):
        from bot.cumpleanos import leer_fecha
        self.assertEqual(leer_fecha("15/03"), (15, 3))
        self.assertEqual(leer_fecha("5-3"), (5, 3))
        self.assertEqual(leer_fecha("29/02"), (29, 2))
        self.assertEqual(leer_fecha("01.12.2001"), (1, 12))
        for mala in ["31/04", "30/02", "0/5", "15/13", "mañana", "15", "15/03/x"]:
            self.assertIsNone(leer_fecha(mala), mala)

    def test_el_29_de_febrero(self):
        from datetime import date

        from bot.cumpleanos import es_hoy
        self.assertTrue(es_hoy(29, 2, date(2027, 2, 28)))
        self.assertFalse(es_hoy(29, 2, date(2028, 2, 28)))
        self.assertTrue(es_hoy(29, 2, date(2028, 2, 29)))

    def test_guardar_ver_y_borrar(self):
        self.assertEqual(self.r("!cumple"), textos.CUMPLE_FORMATO)
        self.assertEqual(self.r("!cumple 15/03"), textos.CUMPLE_OK.format(fecha="15 de marzo"))
        self.assertEqual(self.r("!cumple"), textos.CUMPLE_TUYO.format(fecha="15 de marzo"))
        self.assertEqual(self.db.cumple("123", "uid-1").chat_id, "c")
        #se puede cambiar
        self.r("!cumple 2/11")
        self.assertEqual(self.r("!cumple"), textos.CUMPLE_TUYO.format(fecha="2 de noviembre"))
        self.assertEqual(self.r("!cumple borrar"), textos.CUMPLE_BORRADO)
        self.assertEqual(self.r("!cumple borrar"), textos.CUMPLE_NO_HAY)
        self.assertEqual(self.r("!cumple 31/02"), textos.CUMPLE_FORMATO)

    def test_cambiar_la_fecha_no_da_otra_felicitacion(self):
        self.r("!cumple 15/03")
        self.assertTrue(self.db.marcar_felicitado("123", "uid-1", 2026))
        self.r("!cumple 16/03")
        self.assertEqual(self.db.cumples_sin_felicitar(2026), [])
        self.assertFalse(self.db.marcar_felicitado("123", "uid-1", 2026))
        self.assertEqual(len(self.db.cumples_sin_felicitar(2027)), 1)

    def test_cumples_de_la_semana(self):
        from datetime import date, timedelta
        self.assertEqual(self.r("!cumples"), textos.CUMPLES_VACIO)
        hoy = date.today()
        manana = hoy + timedelta(days=1)
        lejos = hoy + timedelta(days=20)
        self.r(f"!cumple {manana.day}/{manana.month}", autor="uid-2", nick="Steve")
        self.r(f"!cumple {hoy.day}/{hoy.month}")
        self.r(f"!cumple {lejos.day}/{lejos.month}", autor="uid-3", nick="Zombi")
        texto = self.r("!cumples")
        self.assertLess(texto.index("Alex — hoy"), texto.index("Steve — mañana"))
        self.assertNotIn("Zombi", texto)

    def test_cada_comunidad_tiene_los_suyos(self):
        self.r("!cumple 15/03")
        self.assertIsNone(self.db.cumple("999", "uid-1"))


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
