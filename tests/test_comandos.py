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

from bot import comandos, textos
from bot.dibujo import estilo, tarjetas
from bot.funciones.comunidad import normas, ranking
from bot.funciones.eventos.encuestas import GestorEncuestas, elegir_opcion, separar_encuesta
from bot.funciones.eventos.sorteos import leer_sorteo, resolver
from bot.funciones.juegos.trivia import PREGUNTAS, GestorTrivia, interpretar
from bot.funciones.moderacion.borrados import DURACION, MAX_LARGO, RegistroBorrados
from bot.nucleo import tiempo
from bot.nucleo.antispam import Limitador
from bot.nucleo.config import cargar_env
from bot.nucleo.db import BaseDeDatos
from bot.nucleo.tiempo import escribir_duracion, leer_duracion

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
        self.assertEqual(responder("!reglas"), textos.reglas(normas.lista(nueva_db())))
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
        self.assertIn("◆ !trivia ── una pregunta de Minecraft", respuesta)
        self.assertIn("primer intento", respuesta)
        #con el ! delante y en mayúsculas también
        self.assertEqual(responder("!ayuda !TRIVIA"), respuesta)
        #un comando sin detalles enseña solo su línea
        self.assertEqual(responder("!ayuda dado"), "[C]◆ !dado ── tiro un dado con la patita")

    def test_la_ayuda_del_staff_solo_para_el_staff(self):
        self.assertEqual(responder("!ayuda sortear"), textos.AYUDA)
        self.assertIn("termina el sorteo ya", responder("!ayuda sortear", es_staff=True))

    def test_el_indice_lleva_a_cada_seccion(self):
        indice = responder("!ayuda")
        for clave in ("comunidad", "juegos", "eventos"):
            self.assertIn(clave, indice)
        self.assertIn("!ayuda-juegos", indice)
        #el staff ve además su sección
        self.assertNotIn("!ayuda-staff", indice)
        self.assertIn("!ayuda-staff", responder("!ayuda", es_staff=True))
        #y cabe en un solo mensaje del móvil
        self.assertEqual(len(estilo.partir(estilo.vestir(indice))), 1)

    def test_cada_seccion_con_su_comando(self):
        juegos = responder("!ayuda-juegos")
        self.assertIn("[CB]୨ ᴊᴜᴇɢᴏꜱ ୧", juegos)
        self.assertIn("[C]◆ !trivia ── una pregunta de Minecraft", juegos)
        self.assertNotIn("!reglas", juegos)
        #también con espacio
        self.assertEqual(responder("!ayuda juegos"), juegos)
        self.assertIn("!top-rep", responder("!ayuda-comunidad"))

    def test_la_seccion_del_staff_solo_para_el_staff(self):
        self.assertEqual(responder("!ayuda-staff"), textos.SOLO_STAFF)
        self.assertIn("!borrados", responder("!ayuda-staff", es_staff=True))
        #sin ser staff, "!ayuda staff" explica el comando !staff (quién es el staff)
        self.assertIn("quién es el staff", responder("!ayuda staff"))

    def test_ayuda_de_comandos_que_no_salen_en_el_menu(self):
        self.assertIn("!top-dia", responder("!ayuda top"))
        self.assertIn("Bigotes delante", responder("!ayuda top-mensajes"))

    def test_titulo_de_seccion_con_varias_palabras(self):
        self.assertEqual(estilo.titulo_seccion("Para todos"), "[CB]୨ ᴘᴀʀᴀ ᴛᴏᴅᴏꜱ ୧")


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
        for texto in (textos.AYUDA, textos.reglas(["Respeta"]), textos.bienvenida("Alex", ["Respeta"], "", [], [])):
            #empiezan con el título entre picos y llevan la barra de bloques
            self.assertTrue(texto.startswith(f"[CB]{estilo.ABRE} "))
            self.assertIn(estilo.SEPARADOR, texto)


class TestEstiloMinecraft(unittest.TestCase):
    def test_vestir_lo_centra_todo(self):
        self.assertEqual(estilo.vestir("hola"), "[C]hola")
        self.assertEqual(estilo.vestir("[B]negrita\n[CI]ya centrada\n\nlibre"),
                         "[CB]negrita\n[CI]ya centrada\n[C]\n[C]libre")
        #los corchetes que no son códigos se quedan como texto
        self.assertEqual(estilo.vestir("[Perfil|enlace]"), "[C][Perfil|enlace]")

    def test_barra_de_progreso(self):
        self.assertEqual(estilo.barra(5, 7), "▰▰▰▰▰▱▱")
        self.assertEqual(estilo.barra(0, 7), "▱▱▱▱▱▱▱")
        self.assertEqual(estilo.barra(99, 7), "▰▰▰▰▰▰▰")
        self.assertEqual(estilo.barra(1, 0), "▱▱▱▱▱▱▱")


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
        self.assertIn(tiempo.fecha(1_700_000_000), respuesta)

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

        from bot.nucleo import db as modulo_db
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
            ruta = os.path.join(carpeta, "sub", "bot.nucleo.db")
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

    async def make_async_request(self, metodo, ruta, datos=None):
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
        self.assertIn("[B]◆ 1. Annn — 12 de reputación · nivel 3", respuesta)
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
        self.assertIn("[B]◆ 1. ᰨ 🖤 Chubi — 6 de reputación", respuesta)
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
        self.assertIn("[B]◆ 3. Jugador2", respuesta)
        self.assertIn("\n◆ 4. Jugador3", respuesta)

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
            ruta = os.path.join(carpeta, "bot.nucleo.db")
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
        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos):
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
        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos):
            respuesta = top("!top mensajes", db=db, tarjetas=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertEqual(abrir(respuesta.imagen).width, 800)
        self.assertIn("Steve — 1 mensajes", respuesta.respaldo)


class TestFotos(unittest.TestCase):
    def test_no_se_descarga_dos_veces_a_la_vez(self):
        from bot.amino import fotos
        llamadas = []

        async def descarga_lenta(url):
            llamadas.append(url)
            await asyncio.sleep(0.01)
            return b"foto"

        async def probar():
            fotos._memoria.clear()
            with mock.patch("bot.amino.fotos._descargar", descarga_lenta):
                #se empieza por adelantado y, mientras, la pide un comando
                fotos.precargar("https://ejemplo/a.png")
                resultado = await fotos.descargar_foto("https://ejemplo/a.png")
            return resultado

        self.assertEqual(asyncio.run(probar()), b"foto")
        self.assertEqual(llamadas, ["https://ejemplo/a.png"])

    def test_enlaces_que_no_valen(self):
        from bot.amino import fotos
        self.assertIsNone(asyncio.run(fotos.descargar_foto(None)))
        self.assertIsNone(asyncio.run(fotos.descargar_foto("ftp://raro")))


def miembro(uid, hace_horas=1.0, nick=None):
    from datetime import datetime
    momento = datetime.fromtimestamp(1_800_000_000 - hace_horas * 3600, tz=UTC)
    return {"uid": uid, "nickname": nick or uid, "createdTime": momento.strftime("%Y-%m-%dT%H:%M:%SZ")}


class TestBienvenidaMuro(unittest.TestCase):
    AHORA = 1_800_000_000

    def test_la_primera_vez_no_saluda_a_nadie(self):
        from bot.funciones.comunidad.bienvenidas import a_quien_saludar
        db = nueva_db()
        self.assertEqual(a_quien_saludar(db, "302", [miembro("a"), miembro("b")], "bot", self.AHORA), [])
        self.assertTrue(db.comunidad_vista("302"))

    def test_saluda_a_los_nuevos_en_orden_de_llegada(self):
        from bot.funciones.comunidad.bienvenidas import a_quien_saludar
        db = nueva_db()
        a_quien_saludar(db, "302", [miembro("viejo")], "bot", self.AHORA)
        #la lista viene del más nuevo al más antiguo
        lista = [miembro("c", 0.1), miembro("b", 0.5), miembro("viejo", 30)]
        self.assertEqual(a_quien_saludar(db, "302", lista, "bot", self.AHORA), [("b", "b"), ("c", "c")])
        #y no se repite
        self.assertEqual(a_quien_saludar(db, "302", lista, "bot", self.AHORA), [])

    def test_no_saluda_a_antiguos_ni_al_bot(self):
        from bot.funciones.comunidad.bienvenidas import a_quien_saludar
        db = nueva_db()
        a_quien_saludar(db, "302", [], "bot", self.AHORA)
        db.marcar_miembros_vistos("302", ["alguien"])
        lista = [miembro("bot", 0.1), miembro("antiguo", 24 * 5), miembro("nuevo", 1)]
        self.assertEqual(a_quien_saludar(db, "302", lista, "bot", self.AHORA), [("nuevo", "nuevo")])

    def test_como_mucho_diez_por_vuelta(self):
        from bot.funciones.comunidad.bienvenidas import MAX_POR_VUELTA, a_quien_saludar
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


class TestRoleplay(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        self.db.registrar_mensaje("123", "uid-1", "Alex")
        self.db.registrar_mensaje("123", "uid-2", "Steve")

    def rp(self, texto, menciones=(), autor="uid-1", nick="Alex"):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, bot_id="uid-bot",
                       menciones=list(menciones))
        return asyncio.run(comandos.responder(texto, ctx))

    def test_no_pisa_otros_comandos(self):
        from bot.funciones.roleplay import comandos as roleplay
        nombres = roleplay.acciones()
        self.assertEqual(len(nombres), len(set(nombres)))
        for nombre in nombres:
            self.assertIn(nombre, comandos.COMANDOS)
        #cada acción sale en la ayuda o en los detalles
        ayuda = textos.AYUDA_SECCIONES["roleplay"] + textos.DETALLES_AYUDA["bailar"]
        for nombre in nombres:
            self.assertIn(textos.PREFIJO + nombre, ayuda, nombre)

    def test_con_mencion(self):
        for nombre in ("abrazar", "regalar", "flecha"):
            respuesta = self.rp(f"!{nombre} @Steve", ["uid-2"])
            self.assertIsInstance(respuesta, comandos.Respuesta)
            self.assertIn("Alex", respuesta.texto)
            #la mención va entre las marcas invisibles, como la escribe la app
            self.assertIn(estilo.mencion("Steve"), respuesta.texto)
            self.assertEqual(respuesta.menciones, ["uid-2"])

    def test_sin_mencion(self):
        self.assertEqual(self.rp("!abrazar"), textos.ROLEPLAY_FORMATO.format(comando="abrazar"))
        self.assertIn("Alex", self.rp("!bailar"))
        self.assertEqual(self.rp("!abrazar @Alex", ["uid-1"]), textos.ROLEPLAY_A_TI_MISMO)
        from bot.funciones.roleplay.comandos import A_BIGOTES
        respuesta = self.rp("!acariciar @Bigotes", ["uid-bot"])
        self.assertTrue(any(f.format(de="Alex") in respuesta for f in A_BIGOTES))

    def test_bloquear(self):
        self.assertEqual(self.rp("!bloquear @Alex", ["uid-1"], autor="uid-2", nick="Steve"),
                         textos.BLOQUEAR_OK.format(nombre="Alex"))
        self.assertEqual(self.rp("!golpear @Steve", ["uid-2"]), textos.ROLEPLAY_BLOQUEADO)
        #a otros sí les puede hacer roleplay
        self.assertIsInstance(self.rp("!golpear @Zombi", ["uid-3"]), comandos.Respuesta)
        self.assertEqual(self.rp("!desbloquear @Alex", ["uid-1"], autor="uid-2", nick="Steve"),
                         textos.DESBLOQUEAR_OK.format(nombre="Alex"))
        self.assertIsInstance(self.rp("!golpear @Steve", ["uid-2"]), comandos.Respuesta)
        self.assertEqual(self.rp("!desbloquear @Alex", ["uid-1"], autor="uid-2", nick="Steve"),
                         textos.DESBLOQUEAR_NO.format(nombre="Alex"))
        self.assertEqual(self.rp("!bloquear"), textos.BLOQUEAR_FORMATO)


class ClienteChatsFalso:
    """Lo mínimo de AltAmino para !unete y !salir: enlaces, chats y entrar o salir."""

    def __init__(self):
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

    async def make_async_request(self, metodo, ruta, datos=None):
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


class TestEconomia(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        ranking.olvidar()
        #sin misiones del día, para que los premios no cambien las cuentas
        sin_misiones = mock.patch("bot.funciones.economia.reglas_economia.misiones_del_dia", return_value=[])
        sin_misiones.start()
        self.addCleanup(sin_misiones.stop)

    def e(self, texto, autor="uid-1", nick="Alex", menciones=()):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, menciones=list(menciones))
        respuesta = comandos.responder(texto, ctx)
        if asyncio.iscoroutine(respuesta):
            respuesta = asyncio.run(respuesta)
        return respuesta

    def test_diario_y_racha(self):
        from bot.funciones.economia.reglas_economia import esmeraldas_diario
        self.assertIn("+50 esmeraldas", self.e("!diario"))
        self.assertEqual(self.e("!diario"), textos.DIARIO_YA)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 50)
        #ayer cobró: hoy la racha sube
        self.assertEqual(self.db.cobrar_diario("123", "uid-2", "S", "2026-11-28", "2026-11-27",
                                               esmeraldas_diario), (1, 50))
        self.assertEqual(self.db.cobrar_diario("123", "uid-2", "S", "2026-11-29", "2026-11-28",
                                               esmeraldas_diario), (2, 55))
        #y si falla un día, vuelve a empezar
        self.assertEqual(self.db.cobrar_diario("123", "uid-2", "S", "2026-12-01", "2026-11-30",
                                               esmeraldas_diario), (1, 50))
        self.assertEqual(esmeraldas_diario(100), esmeraldas_diario(11))

    def test_minar_y_esperar(self):
        texto = self.e("!minar")
        self.assertIn("Alex", texto)
        cosas = self.db.inventario("123", "uid-1")
        self.assertTrue(cosas)
        self.assertTrue(self.e("!minar").startswith("Aún estás descansando"))
        #otra acción tiene su propia espera
        self.assertNotIn("descansando", self.e("!pescar"))
        #lo minado sigue en el inventario después de pescar
        despues = self.db.inventario("123", "uid-1")
        for material, cantidad in cosas.items():
            self.assertGreaterEqual(despues[material], cantidad)

    def test_botin_valido(self):
        import random as azar_mod

        from bot.funciones.economia.reglas_economia import ACCIONES, MATERIALES, botin
        azar = azar_mod.Random(1)
        for accion in ACCIONES:
            for _ in range(50):
                for material, cantidad in botin(accion, azar).items():
                    self.assertIn(material, MATERIALES)
                    self.assertGreater(cantidad, 0)

    def test_leer_materiales(self):
        from bot.funciones.economia.reglas_economia import leer_material
        self.assertEqual(leer_material("Diamantes"), "diamante")
        self.assertEqual(leer_material("carbon"), "carbon")
        self.assertEqual(leer_material("CARBÓN"), "carbon")
        self.assertEqual(leer_material("pez globo"), "pez_globo")
        self.assertEqual(leer_material("tronco de roble"), "roble")
        self.assertIsNone(leer_material("netherita"))

    def test_vender(self):
        self.db.guardar_materiales("123", "uid-1", {"diamante": 2, "carbon": 5})
        self.assertEqual(self.e("!vender diamante 1"),
                         textos.VENDER_OK.format(cosas="1 Diamante", ganado="25", total="25"))
        self.assertEqual(self.e("!vender diamante 5"),
                         textos.VENDER_NO_TIENES.format(material="Diamante", tienes=1))
        self.assertEqual(self.e("!vender netherita"), textos.VENDER_FORMATO)
        #sin cantidad, todos los de ese material
        self.assertIn("5 Carbón", self.e("!vender carbón"))
        self.assertEqual(self.db.inventario("123", "uid-1"), {"diamante": 1})
        self.assertIn("1 Diamante", self.e("!vender todo"))
        self.assertEqual(self.e("!vender todo"), textos.VENDER_NADA)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 25 + 10 + 25)

    def test_una_venta_imposible_no_cambia_nada(self):
        self.db.guardar_materiales("123", "uid-1", {"diamante": 1, "carbon": 1})
        self.assertIsNone(self.db.vender("123", "uid-1", "Alex", {"diamante": (1, 25), "carbon": (9, 2)}))
        self.assertEqual(self.db.inventario("123", "uid-1"), {"carbon": 1, "diamante": 1})
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 0)

    def test_inventario_y_saldo(self):
        self.assertIn("Vacío", self.e("!inventario"))
        self.db.guardar_materiales("123", "uid-1", {"oro": 2})
        self.e("!diario")
        texto = self.e("!bolsa")
        self.assertIn("Oro — 2 (vale 16)", texto)
        self.assertIn("Esmeraldas: 50", texto)
        self.assertEqual(self.e("!esmeraldas"), textos.ESMERALDAS_TUYAS.format(cantidad="50"))
        self.db.registrar_mensaje("123", "uid-2", "Steve")
        self.assertEqual(self.e("!esmeraldas @Steve", menciones=["uid-2"]),
                         textos.ESMERALDAS_DE.format(nombre="Steve", cantidad="0"))

    def test_top_esmeraldas(self):
        self.e("!diario")
        self.e("!diario", autor="uid-2", nick="Steve")
        self.db.guardar_materiales("123", "uid-2", {"diamante": 1})
        self.e("!vender todo", autor="uid-2", nick="Steve")
        texto = self.e("!top-esmeraldas")
        self.assertLess(texto.index("Steve"), texto.index("Alex"))


class TestEconomiaAvanzada(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        for uid, nick in (("uid-1", "Alex"), ("uid-2", "Steve")):
            self.db.registrar_mensaje("123", uid, nick)
        sin_misiones = mock.patch("bot.funciones.economia.reglas_economia.misiones_del_dia", return_value=[])
        sin_misiones.start()
        self.addCleanup(sin_misiones.stop)

    def e(self, texto, autor="uid-1", nick="Alex", menciones=()):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, menciones=list(menciones),
                       bot_id="uid-bot")
        respuesta = comandos.responder(texto, ctx)
        if asyncio.iscoroutine(respuesta):
            respuesta = asyncio.run(respuesta)
        return respuesta

    def test_craftear_palos_con_cualquier_tronco(self):
        self.assertEqual(self.e("!craftear"), textos.CRAFTEAR_FORMATO)
        self.assertTrue(self.e("!craftear palos").startswith("Te falta material"))
        self.db.guardar_materiales("123", "uid-1", {"abeto": 1})
        self.assertTrue(self.e("!craftear palos").startswith("Crafteado: 4 Palo"))
        self.assertEqual(self.db.inventario("123", "uid-1"), {"palo": 4})
        #los palos no se venden
        self.assertEqual(self.e("!vender palos"), textos.VENDER_SIN_PRECIO.format(material="Palo"))
        self.assertEqual(self.e("!vender todo"), textos.VENDER_NADA)

    def test_craftear_una_herramienta(self):
        self.db.guardar_materiales("123", "uid-1", {"hierro": 3, "palo": 2, "carbon": 1})
        self.assertIn("Pico de hierro", self.e("!craftear pico de hierro"))
        self.assertEqual(self.db.herramientas("123", "uid-1"), {"pico_hierro"})
        self.assertEqual(self.db.inventario("123", "uid-1"), {"carbon": 1})
        self.db.guardar_materiales("123", "uid-1", {"hierro": 3, "palo": 2})
        self.assertEqual(self.e("!craftear pico de hierro"),
                         textos.CRAFTEAR_YA_LA_TIENES.format(herramienta="Pico de hierro"))
        self.assertIn("ya la tienes", self.e("!recetas"))
        self.assertIn("Pico de hierro", self.e("!inventario"))
        self.assertIn("con Pico de hierro", self.e("!minar"))

    def test_las_herramientas_mejoran_el_botin(self):
        import random as azar_mod

        from bot.funciones.economia.reglas_economia import botin, mejor_herramienta
        self.assertEqual(mejor_herramienta("minar", {"pico_piedra", "pico_diamante", "cana"}), "pico_diamante")
        self.assertIsNone(mejor_herramienta("talar", {"pico_piedra"}))

        def diamantes(herramienta):
            azar = azar_mod.Random(7)
            return sum(botin("minar", azar, herramienta).get("diamante", 0) for _ in range(3000))

        self.assertGreater(diamantes("pico_diamante"), diamantes(None))

    def test_dar(self):
        self.e("!diario")
        self.assertEqual(self.e("!dar"), textos.DAR_FORMATO)
        self.assertEqual(self.e("!dar @Alex 5", menciones=["uid-1"]), textos.DAR_A_TI_MISMO)
        respuesta = self.e("!dar @Steve 20", menciones=["uid-2"])
        self.assertEqual(respuesta.menciones, ["uid-2"])
        self.assertEqual((self.db.esmeraldas("123", "uid-1"), self.db.esmeraldas("123", "uid-2")), (30, 20))
        self.assertEqual(self.e("!dar @Steve 999", menciones=["uid-2"]),
                         textos.DAR_NO_TIENES.format(cosa="esmeraldas"))
        self.db.guardar_materiales("123", "uid-1", {"pez_globo": 2})
        self.e("!dar @Steve 2 pez globo", menciones=["uid-2"])
        self.assertEqual(self.db.inventario("123", "uid-2"), {"pez_globo": 2})
        self.assertEqual(self.db.inventario("123", "uid-1"), {})

    def test_tienda_titulo_y_mascota(self):
        self.assertIn("Lobo (lobo)", self.e("!tienda"))
        self.assertEqual(self.e("!comprar"), textos.COMPRAR_FORMATO)
        self.assertTrue(self.e("!comprar lobo").startswith("Lobo cuesta"))
        #le doy esmeraldas directamente para no depender del diario
        with self.db._con:
            self.db._con.execute("UPDATE usuarios SET esmeraldas = 1000 WHERE user_id = 'uid-1'")
        self.assertEqual(self.e("!comprar lobo"), textos.COMPRAR_MASCOTA.format(nombre="Lobo"))
        self.assertEqual(self.e("!comprar lobo"), textos.COMPRAR_YA.format(nombre="Lobo"))
        self.assertEqual(self.e("!comprar aprendiz de minero"),
                         textos.COMPRAR_TITULO.format(nombre="Aprendiz de minero"))
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 1000 - 500 - 150)
        self.assertIn("lobo", self.e("!mascota"))
        self.assertIn("Aprendiz de minero", self.e("!titulo"))
        self.assertEqual(self.e("!titulo leyenda"), textos.NO_LO_TIENES)
        perfil = self.e("!perfil")
        self.assertIn("Aprendiz de minero", perfil)
        self.assertIn("Lobo", perfil)
        self.assertEqual(self.e("!titulo quitar"), textos.QUITADO)
        self.assertNotIn("Aprendiz de minero", self.e("!perfil"))

    def test_mercado(self):
        self.db.guardar_materiales("123", "uid-1", {"diamante": 5})
        self.assertEqual(self.e("!mercado vender diamante 3"), textos.MERCADO_FORMATO)
        puesta = self.e("!mercado vender diamante 3 100")
        self.assertIn("#1", puesta)
        self.assertEqual(self.db.inventario("123", "uid-1"), {"diamante": 2})
        self.assertIn("3 Diamante por 100", self.e("!mercado"))
        self.assertEqual(self.e("!mercado comprar 1"), textos.MERCADO_PROPIA)
        #Steve no tiene esmeraldas
        self.assertTrue(self.e("!mercado comprar 1", autor="uid-2", nick="Steve").startswith("3 Diamante cuesta"))
        with self.db._con:
            self.db._con.execute("UPDATE usuarios SET esmeraldas = 150 WHERE user_id = 'uid-2'")
        vendida = self.e("!mercado comprar 1", autor="uid-2", nick="Steve")
        self.assertEqual(vendida.menciones, ["uid-1"])
        self.assertEqual(self.db.inventario("123", "uid-2"), {"diamante": 3})
        self.assertEqual((self.db.esmeraldas("123", "uid-1"), self.db.esmeraldas("123", "uid-2")), (95, 50))  #el vendedor cobra menos la comisión del 5 %
        self.assertEqual(self.e("!mercado comprar 1", autor="uid-2", nick="Steve"), textos.MERCADO_NO_EXISTE)

    def test_mercado_quitar_y_limite(self):
        self.db.guardar_materiales("123", "uid-1", {"carbon": 10})
        for _ in range(3):
            self.e("!mercado vender carbon 1 5")
        self.assertEqual(self.e("!mercado vender carbon 1 5"), textos.MERCADO_LIMITE.format(maximo=3))
        self.assertEqual(self.e("!mercado quitar 1", autor="uid-2", nick="Steve"), textos.MERCADO_NO_ES_TUYA)
        self.assertEqual(self.e("!mercado quitar 1"), textos.MERCADO_QUITADA.format(cosa="1 Carbón"))
        self.assertEqual(self.db.inventario("123", "uid-1"), {"carbon": 8})


class TestMisiones(unittest.TestCase):
    def test_siempre_las_mismas_el_mismo_dia(self):
        from bot.funciones.economia.reglas_economia import MISIONES_AL_DIA, misiones_del_dia
        hoy = misiones_del_dia("uid-1", "2026-11-29")
        self.assertEqual(hoy, misiones_del_dia("uid-1", "2026-11-29"))
        self.assertEqual(len(hoy), MISIONES_AL_DIA)

    def test_completar_una_mision_da_el_premio(self):
        db = nueva_db()
        mision = [("minar", "Mina {meta} veces", 2, 40)]
        with mock.patch("bot.funciones.economia.reglas_economia.misiones_del_dia", return_value=mision):
            def minar():
                db.poner_espera("123", "uid-1", "minar", 0)
                return responder("!minar", db=db, autor_id="uid-1")

            self.assertNotIn("Misión cumplida", minar())
            self.assertIn("Misión cumplida", minar())
            #ya cobrada: no se paga dos veces
            self.assertNotIn("Misión cumplida", minar())
            self.assertEqual(db.esmeraldas("123", "uid-1"), 40)
            self.assertIn("hecha", responder("!misiones", db=db, autor_id="uid-1"))


class TestServicios(unittest.TestCase):
    def test_leer_direccion(self):
        from bot.funciones.juegos.externo import leer_direccion
        self.assertEqual(leer_direccion("MC.Ejemplo.com"), "mc.ejemplo.com")
        self.assertEqual(leer_direccion("https://mc.ejemplo.com/"), "mc.ejemplo.com")
        self.assertEqual(leer_direccion("mc.ejemplo.com:25566"), "mc.ejemplo.com:25566")
        self.assertEqual(leer_direccion("123.45.67.89"), "123.45.67.89")
        for mala in ["localhost", "mc.ejemplo.com:99999", "mc ejemplo.com", "a/b.com", "-a.com",
                     "x" * 120 + ".com", "mc.ejemplo.com:abc"]:
            self.assertIsNone(leer_direccion(mala), mala)

    def test_leer_estado(self):
        from bot.funciones.juegos.externo import leer_estado
        apagado = leer_estado("a.com", {"online": False})
        self.assertFalse(apagado.encendido)
        encendido = leer_estado("a.com", {"online": True, "players": {"online": 5, "max": 20},
                                          "version": "1.21", "motd": {"clean": [" Hola ", "", "mundo"]}})
        self.assertEqual((encendido.jugadores, encendido.maximo, encendido.motd), (5, 20, "Hola mundo"))

    def server(self, texto, estado=None, falla=False):
        from bot.funciones.juegos.externo import EstadoServidor

        async def falso(direccion):
            if falla:
                raise TimeoutError
            return estado or EstadoServidor(direccion, True, 1234, 5000, "1.21", "Bienvenidos")

        with mock.patch("bot.funciones.juegos.externo.estado_servidor", falso):
            return asyncio.run(comandos.responder(texto, contexto()))

    def test_server(self):
        from bot.funciones.juegos.externo import EstadoServidor
        self.assertEqual(self.server("!server"), textos.SERVER_FORMATO)
        self.assertEqual(self.server("!server nada"), textos.SERVER_FORMATO)
        texto = self.server("!server mc.ejemplo.com")
        self.assertIn("mc.ejemplo.com", texto)
        self.assertIn("1.234 de 5.000", texto)
        self.assertIn("Bienvenidos", texto)
        self.assertEqual(self.server("!server mc.ejemplo.com", EstadoServidor("mc.ejemplo.com", False)),
                         textos.SERVER_APAGADO.format(direccion="mc.ejemplo.com"))
        self.assertEqual(self.server("!server mc.ejemplo.com", falla=True), textos.SERVER_ERROR)

    def test_leer_articulo_wiki(self):
        from bot.funciones.juegos.externo import MAXIMO_RESUMEN, leer_articulo
        self.assertIsNone(leer_articulo({"batchcomplete": True}))
        articulo = leer_articulo({"query": {"pages": [{"title": "Portal del Nether", "extract": "Un  portal.\nSirve.",
                                                         "fullurl": "https://es.minecraft.wiki/w/Portal_del_Nether"}]}})
        self.assertEqual(articulo.resumen, "Un portal. Sirve.")
        self.assertEqual(articulo.enlace, "https://es.minecraft.wiki/w/Portal_del_Nether")
        largo = leer_articulo({"query": {"pages": [{"title": "Largo", "extract": "Frase muy larga. " * 60}]}})
        self.assertLessEqual(len(largo.resumen), MAXIMO_RESUMEN)
        self.assertTrue(largo.resumen.endswith("."))
        self.assertEqual(largo.enlace, "https://es.minecraft.wiki/w/Largo")

    def wiki(self, texto, articulo=None, falla=False):
        async def falso(termino):
            if falla:
                raise TimeoutError
            return articulo

        with mock.patch("bot.funciones.juegos.externo.buscar_wiki", falso):
            return asyncio.run(comandos.responder(texto, contexto()))

    def test_wiki(self):
        from bot.funciones.juegos.externo import ArticuloWiki
        self.assertEqual(self.wiki("!wiki"), textos.WIKI_FORMATO)
        self.assertEqual(self.wiki("!wiki zzz"), textos.WIKI_NADA.format(termino="zzz"))
        self.assertEqual(self.wiki("!wiki ajolote", falla=True), textos.WIKI_ERROR)
        texto = self.wiki("!wiki ajolote", ArticuloWiki("Ajolote", "Una criatura pasiva.",
                                                         "https://es.minecraft.wiki/w/Ajolote"))
        self.assertIn("Una criatura pasiva.", texto)
        self.assertIn("https://es.minecraft.wiki/w/Ajolote", texto)
        self.assertIn("CC BY-NC-SA", texto)

    def test_nether(self):
        from bot.funciones.juegos import coordenadas
        self.assertEqual(coordenadas.leer(["800,", "64,", "-240"]), (800.0, 64.0, -240.0))
        self.assertEqual(coordenadas.leer(["x:800", "z:-240"]), (800.0, None, -240.0))
        for malo in [[], ["hola"], ["1"], ["1", "2", "3", "4"], ["99999999", "0"]]:
            self.assertIsNone(coordenadas.leer(malo), malo)
        #se redondea hacia abajo, como en el juego
        self.assertEqual(coordenadas.al_nether(-1, 15), (-1, 1))
        self.assertEqual(coordenadas.a_superficie(100, -30), (800, -240))
        texto = responder("!nether 800 64 -240")
        self.assertIn("X 100 · Y 64 · Z -30", texto)
        self.assertIn("X 800 · Y 64 · Z -240", texto)
        self.assertIn("X 800 · Z -240", responder("!superficie 100 -30"))
        self.assertEqual(responder("!nether"), textos.NETHER_FORMATO)
        self.assertEqual(responder("!superficie a b"), textos.SUPERFICIE_FORMATO)

    def test_novedades_solo_staff(self):
        db = nueva_db()
        self.assertEqual(responder("!novedades aquí", db=db, chat_id="c"), textos.SOLO_STAFF)
        self.assertEqual(responder("!novedades aquí", db=db, chat_id="c", es_staff=True), textos.NOVEDADES_OK)
        self.assertEqual(db.ajuste("novedades_chat:123"), "c")
        self.assertEqual(responder("!novedades", db=db, chat_id="c", es_staff=True), textos.NOVEDADES_AQUI)
        self.assertEqual(responder("!novedades no", db=db, chat_id="c", es_staff=True),
                         textos.NOVEDADES_QUITADAS)
        self.assertIsNone(db.ajuste("novedades_chat:123"))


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


class AltAminoMantenimientoFalso:
    """Lo mínimo para el mantenimiento: lista de chats, biografía y mensajes."""

    def __init__(self):
        self.req = self
        self.biografia = "¡Miau! Soy Bigotes"
        #chats del bot: (id, tipo); el privado (tipo 0) no recibe avisos
        self.chats = [("chat-general", 2), ("chat-grupo", 1), ("chat-privado", 0)]
        self.enviados = []
        self.userId = "uid-bot"

    async def make_async_request(self, metodo, ruta, datos=None):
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


class TestMantenimiento(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        self.falso = AltAminoMantenimientoFalso()
        self.apagado = []
        pausa = mock.patch("bot.funciones.staff.mantenimiento.PAUSA_ENTRE_AVISOS", 0)
        pausa.start()
        self.addCleanup(pausa.stop)

    def irse(self, texto, staff=True, chat="chat-general"):
        async def correr():
            ctx = contexto(db=self.db, es_staff=staff, chat_id=chat, bot_id="uid-bot",
                           sub_client=self.falso, enviar_a=self.falso.enviar_a,
                           apagar=lambda: self.apagado.append(True))
            with mock.patch("bot.funciones.staff.mantenimiento.ESPERA_APAGADO", 0):
                respuesta = comandos.responder(texto, ctx)
                if asyncio.iscoroutine(respuesta):
                    respuesta = await respuesta
                await asyncio.sleep(0.01)
            return respuesta

        return asyncio.run(correr())

    def test_solo_staff(self):
        self.assertEqual(self.irse("!mantenimiento", staff=False), textos.SOLO_STAFF)
        self.assertEqual(self.apagado, [])

    def test_avisa_cambia_la_biografia_y_se_apaga(self):
        self.assertIsNone(self.irse("!mantenimiento nuevas funciones"))
        avisados = [chat for chat, _ in self.falso.enviados]
        self.assertEqual(avisados, ["chat-general", "chat-grupo"])
        self.assertIn("nuevas funciones", self.falso.enviados[0][1])
        self.assertTrue(self.falso.biografia.startswith("[CB]୨ ᴇɴ ᴍᴀɴᴛᴇɴɪᴍɪᴇɴᴛᴏ ୧\n[CI]nuevas funciones"))
        self.assertTrue(self.falso.biografia.endswith("¡Miau! Soy Bigotes"))
        self.assertEqual(self.apagado, [True])

    def test_desde_un_chat_privado_responde_ahi(self):
        self.assertEqual(self.irse("!mantenimiento", chat="chat-privado"),
                         textos.MANTENIMIENTO_OK.format(chats=2))

    def test_al_volver_deja_todo_como_estaba(self):
        from bot.funciones.staff import mantenimiento
        self.irse("!mantenimiento")
        self.falso.enviados.clear()
        asyncio.run(mantenimiento.volver(self.falso, self.db))
        self.assertEqual(self.falso.biografia, "¡Miau! Soy Bigotes")
        self.assertEqual([c for c, _ in self.falso.enviados], ["chat-general", "chat-grupo"])
        self.assertIn("He vuelto", self.falso.enviados[0][1])
        #la segunda vez ya no hay nada que hacer: un reinicio normal no avisa
        self.falso.enviados.clear()
        asyncio.run(mantenimiento.volver(self.falso, self.db))
        self.assertEqual(self.falso.enviados, [])

    def test_si_falla_no_se_apaga(self):
        self.falso.chats = None  #la lista de chats falla
        self.assertEqual(self.irse("!mantenimiento"), textos.MANTENIMIENTO_ERROR)
        self.assertEqual(self.apagado, [])


class TestMatrimonio(unittest.TestCase):
    def setUp(self):
        from bot.funciones.roleplay.matrimonio import GestorPropuestas
        self.ahora = [1000.0]
        self.propuestas = GestorPropuestas(reloj=lambda: self.ahora[0])
        self.db = nueva_db()
        for uid, nick in (("uid-1", "Alex"), ("uid-2", "Steve"), ("uid-3", "Zombi")):
            self.db.registrar_mensaje("123", uid, nick)

    def m(self, texto, autor="uid-1", nick="Alex", menciones=()):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, bot_id="uid-bot",
                       menciones=list(menciones), propuestas=self.propuestas)
        respuesta = comandos.responder(texto, ctx)
        if asyncio.iscoroutine(respuesta):
            respuesta = asyncio.run(respuesta)
        return respuesta

    def test_proponer_y_aceptar(self):
        propuesta = self.m("!casarse @Steve", menciones=["uid-2"])
        self.assertEqual(propuesta.menciones, ["uid-2"])
        self.assertIn("@Steve", propuesta.texto)
        boda = self.m("!aceptar", autor="uid-2", nick="Steve")
        self.assertEqual(boda.menciones, ["uid-1"])
        self.assertEqual(self.db.pareja("123", "uid-1").pareja_id, "uid-2")
        self.assertEqual(self.db.pareja("123", "uid-2").pareja_nick, "Alex")
        #ya no queda nada que aceptar
        self.assertEqual(self.m("!aceptar", autor="uid-2", nick="Steve"), textos.NADA_PENDIENTE)

    def test_rechazar_y_caducar(self):
        self.m("!casarse @Steve", menciones=["uid-2"])
        self.assertEqual(self.m("!rechazar", autor="uid-2", nick="Steve").menciones, ["uid-1"])
        self.assertIsNone(self.db.pareja("123", "uid-1"))
        self.m("!casarse @Steve", menciones=["uid-2"])
        self.ahora[0] += 301
        self.assertEqual(self.m("!aceptar", autor="uid-2", nick="Steve"), textos.NADA_PENDIENTE)

    def test_casos_que_no_valen(self):
        self.assertEqual(self.m("!casarse"), textos.CASARSE_FORMATO)
        self.assertEqual(self.m("!casarse @Alex", menciones=["uid-1"]), textos.CASARSE_MISMO)
        self.assertEqual(self.m("!casarse @Bigotes", menciones=["uid-bot"]), textos.CASARSE_BIGOTES)
        self.db.casar("123", "uid-2", "Steve", "uid-3", "Zombi")
        self.assertEqual(self.m("!casarse @Steve", menciones=["uid-2"]),
                         textos.CASARSE_OTRO_CASADO.format(nombre="Steve"))
        self.assertEqual(self.m("!casarse @Alex", autor="uid-2", nick="Steve", menciones=["uid-1"]),
                         textos.CASARSE_YA_CASADO)

    def test_si_se_casa_con_otro_antes_de_aceptar(self):
        self.m("!casarse @Steve", menciones=["uid-2"])
        self.db.casar("123", "uid-1", "Alex", "uid-3", "Zombi")
        self.assertEqual(self.m("!aceptar", autor="uid-2", nick="Steve"), textos.CASARSE_LLEGO_TARDE)
        self.assertEqual(self.db.pareja("123", "uid-2"), None)

    def test_una_propuesta_nueva_sustituye_a_la_anterior(self):
        self.m("!casarse @Steve", menciones=["uid-2"])
        self.m("!casarse @Zombi", menciones=["uid-3"])
        self.assertEqual(self.m("!aceptar", autor="uid-2", nick="Steve"), textos.NADA_PENDIENTE)
        self.assertIsInstance(self.m("!aceptar", autor="uid-3", nick="Zombi"), comandos.Respuesta)

    def test_divorcio(self):
        self.assertEqual(self.m("!divorcio"), textos.DIVORCIO_NO)
        self.db.casar("123", "uid-1", "Alex", "uid-2", "Steve")
        self.assertEqual(self.m("!divorcio", autor="uid-2", nick="Steve"),
                         textos.DIVORCIO_OK.format(pareja="Alex"))
        self.assertIsNone(self.db.pareja("123", "uid-1"))
        self.assertIsNone(self.db.pareja("123", "uid-2"))

    def test_sale_en_el_perfil(self):
        self.db.casar("123", "uid-1", "Alex", "uid-2", "Steve")
        texto = self.m("!perfil")
        self.assertIn("Steve desde el", texto)


class TestJuegosRapidos(unittest.TestCase):
    def j(self, texto, menciones=(), **datos):
        ctx = contexto(autor_id="uid-1", autor_nick="Alex", bot_id="uid-bot",
                       menciones=list(menciones), **datos)
        respuesta = comandos.responder(texto, ctx)
        if asyncio.iscoroutine(respuesta):
            respuesta = asyncio.run(respuesta)
        return respuesta

    def test_8ball(self):
        from bot.funciones.juegos.azar import RESPUESTAS_8BALL
        self.assertEqual(self.j("!8ball"), textos.BOLA_FORMATO)
        texto = self.j("!8ball ¿lloverá?")
        self.assertIn("¿lloverá?", texto)
        self.assertTrue(any(r in texto for r in RESPUESTAS_8BALL))

    def test_ruleta(self):
        from bot.funciones.juegos.azar import PREMIOS_RULETA
        texto = self.j("!ruleta")
        self.assertIn("Alex", texto)
        self.assertTrue(any(p in texto for p, _ in PREMIOS_RULETA))

    def test_la_compatibilidad_no_cambia(self):
        from bot.funciones.juegos.azar import compatibilidad
        valores = {compatibilidad("a", "b") for _ in range(5)} | {compatibilidad("b", "a")}
        self.assertEqual(len(valores), 1)
        for i in range(50):
            self.assertTrue(0 <= compatibilidad(f"u{i}", "x") <= 100)

    def test_nombre_de_pareja(self):
        from bot.funciones.juegos.azar import nombre_pareja
        self.assertEqual(nombre_pareja("Alex", "Steve"), "Aleve")
        self.assertEqual(nombre_pareja("A", "B"), "AB")

    def test_ship_en_texto(self):
        from bot.funciones.juegos.azar import compatibilidad
        self.assertEqual(self.j("!ship"), textos.SHIP_FORMATO)
        self.assertEqual(self.j("!ship @a @a", ["uid-2", "uid-2"]), textos.SHIP_MISMO)
        texto = self.j("!ship @Steve", ["uid-2"])
        self.assertIn(f"{compatibilidad('uid-1', 'uid-2')}%", texto)
        self.assertIn("ᴀʟᴇx", texto)
        #con Bigotes siempre sale 100
        self.assertIn("100%", self.j("!ship @Bigotes", ["uid-bot"]))

    def test_ship_como_tarjeta(self):
        async def sin_fotos(enlaces):
            return [None] * len(enlaces)

        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos):
            respuesta = self.j("!ship @a @b", ["uid-2", "uid-3"], tarjetas=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertTrue(respuesta.imagen.startswith(b"\xff\xd8"))
        self.assertIn("%", respuesta.respaldo)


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
        from bot.funciones.comunidad.cumpleanos import leer_fecha
        self.assertEqual(leer_fecha("15/03"), (15, 3))
        self.assertEqual(leer_fecha("5-3"), (5, 3))
        self.assertEqual(leer_fecha("29/02"), (29, 2))
        self.assertEqual(leer_fecha("01.12.2001"), (1, 12))
        for mala in ["31/04", "30/02", "0/5", "15/13", "mañana", "15", "15/03/x"]:
            self.assertIsNone(leer_fecha(mala), mala)

    def test_el_29_de_febrero(self):
        from datetime import date

        from bot.funciones.comunidad.cumpleanos import es_hoy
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
        from datetime import timedelta
        self.assertEqual(self.r("!cumples"), textos.CUMPLES_VACIO)
        hoy = tiempo.hoy()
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


class TestZonaHoraria(unittest.TestCase):
    def tearDown(self):
        tiempo.usar_zona("America/Bogota")

    def test_las_fechas_van_con_la_hora_de_la_comunidad(self):
        #el 1 de enero de 1970 a las 00:00 UTC en Bogotá aún era 31 de diciembre
        tiempo.usar_zona("America/Bogota")
        self.assertEqual(tiempo.fecha(0), "31/12/1969")
        self.assertEqual(tiempo.fecha(0, "%H:%M"), "19:00")
        tiempo.usar_zona("Europe/Madrid")
        self.assertEqual(tiempo.fecha(0), "01/01/1970")
        self.assertEqual(tiempo.ahora().tzinfo.key, "Europe/Madrid")

    def test_zona_por_defecto_y_zona_mala(self):
        from bot.nucleo.config import Config
        with mock.patch.dict(os.environ, {"BOT_ZONA_HORARIA": ""}), mock.patch("bot.nucleo.config.cargar_env"):
            self.assertEqual(Config.desde_entorno().zona_horaria, "America/Bogota")
        with mock.patch.dict(os.environ, {"BOT_ZONA_HORARIA": "Marte/Base"}),              mock.patch("bot.nucleo.config.cargar_env"), self.assertRaises(SystemExit):
            Config.desde_entorno()


class TestDatos(unittest.TestCase):
    """Los archivos de bot/datos/ tienen que estar bien escritos: si alguien añade una pregunta o
    una frase con un fallo, esta prueba lo dice antes de que llegue al chat."""

    def test_trivia(self):
        from bot import datos
        preguntas = datos.cargar("trivia")["preguntas"]
        vistas = set()
        for p in preguntas:
            self.assertEqual(set(p), {"categoria", "pregunta", "correcta", "incorrectas"}, p)
            self.assertEqual(len(p["incorrectas"]), 3, p["pregunta"])
            self.assertNotIn(p["correcta"], p["incorrectas"], p["pregunta"])
            self.assertNotIn(p["pregunta"], vistas, "pregunta repetida")
            vistas.add(p["pregunta"])

    def test_roleplay(self):
        from bot import datos
        rp = datos.cargar("roleplay")
        for nombre, accion in rp["con_mencion"].items():
            for frase in accion["frases"]:
                self.assertIn("{de}", frase, nombre)
                self.assertIn("{para}", frase, nombre)
        for nombre, accion in rp["sin_mencion"].items():
            for frase in accion["frases"]:
                self.assertIn("{de}", frase, nombre)
                self.assertNotIn("{para}", frase, nombre)
        self.assertTrue(all("{de}" in f for f in rp["a_bigotes"]))

    def test_juegos_y_consejos(self):
        from bot import datos
        j = datos.cargar("juegos")
        self.assertTrue(j["respuestas_8ball"])
        self.assertTrue(all(p["peso"] > 0 for p in j["premios_ruleta"]))
        #las frases del ship van de mayor a menor y la última empieza en 0
        desdes = [f["desde"] for f in j["frases_ship"]]
        self.assertEqual(desdes, sorted(desdes, reverse=True))
        self.assertEqual(desdes[-1], 0)
        self.assertTrue(all("{mascota}" in f and "{nombre}" in f for f in j["acciones_mascota"]))
        self.assertTrue(datos.cargar("consejos")["consejos"])


class TestAjustes(unittest.TestCase):
    def setUp(self):
        from bot.nucleo.ajustes import Ajustes
        from bot.nucleo.config import Config
        self.db = nueva_db()
        #un .env antiguo con las tarjetas apagadas
        self.config = Config(email="", password="", device_id=None, comunidad_id="", tarjetas=False)
        self.ajustes = Ajustes(self.db, self.config)

    def tearDown(self):
        tiempo.usar_zona("America/Bogota")

    def c(self, texto, staff=True):
        return responder(texto, db=self.db, es_staff=staff, ajustes=self.ajustes)

    def test_por_defecto_vale_el_env_y_si_no_el_de_siempre(self):
        self.assertFalse(self.ajustes.si("tarjetas"))
        self.assertTrue(self.ajustes.si("formato"))
        self.assertEqual(self.ajustes.numero("espera"), 3)
        self.assertEqual(self.ajustes.valor("normas"), "")
        from bot.nucleo.ajustes import Ajustes
        self.assertEqual(Ajustes(self.db).valor("tarjetas"), "si")

    def test_cambiar_y_quitar(self):
        self.assertEqual(self.c("!config tarjetas sí"), textos.config_ok("tarjetas", "si", True))
        self.assertIn("✅ sí", self.c("!config tarjetas sí"))
        self.assertTrue(self.ajustes.si("tarjetas"))
        #quitar vuelve a lo del .env
        self.c("!config tarjetas quitar")
        self.assertFalse(self.ajustes.si("tarjetas"))
        self.assertEqual(self.c("!config espera 5"), textos.config_ok("espera", "5", False))
        self.c("!config normas https://altamino.top/blog/normas")
        self.assertEqual(self.ajustes.valor("normas"), "https://altamino.top/blog/normas")

    def test_valores_malos(self):
        for texto in ["!config tarjetas quizas", "!config espera mucho", "!config espera 9999",
                      "!config normas no-es-enlace", "!config zona-horaria Marte/Base"]:
            self.assertTrue(self.c(texto).startswith("Ese valor no sirve"), texto)
        self.assertEqual(self.c("!config nada si"), textos.CONFIG_NO_EXISTE.format(clave="nada"))

    def test_la_zona_se_aplica_al_momento(self):
        self.c("!config zona-horaria Europe/Madrid")
        self.assertEqual(tiempo.ahora().tzinfo.key, "Europe/Madrid")

    def test_lista_y_solo_staff(self):
        lista = self.c("!config")
        for clave in ("formato", "tarjetas", "espera", "zona-horaria", "normas"):
            self.assertIn(clave, lista)
        #los si/no se ven con ✅ y ❌, por apartados, y sin detalles técnicos ni del servidor
        self.assertIn("✅ formato", lista)
        self.assertIn("❌ automod", lista)
        self.assertIn("[CU]Moderación", lista)
        for oculto in ("ia-modelo", ".env", "BOT_"):
            self.assertNotIn(oculto, lista)
        #uno solo: para qué sirve y cómo cambiarlo
        uno = self.c("!config despedida")
        self.assertIn("despedida: ❌ no", uno)
        self.assertIn("!config despedida si", uno)
        self.assertEqual(self.c("!config tarjetas si", staff=False), textos.SOLO_STAFF)


class TestNormasYStaff(unittest.TestCase):
    def setUp(self):
        from bot.funciones.comunidad import equipo
        equipo.olvidar()
        self.db = nueva_db()

    def test_normas_editables(self):
        originales = normas.lista(self.db)
        self.assertEqual(responder("!regla añadir No pidas rangos", db=self.db), textos.SOLO_STAFF)
        self.assertEqual(responder("!regla añadir No pidas rangos", db=self.db, es_staff=True),
                         textos.REGLA_ANADIDA.format(total=len(originales) + 1))
        self.assertIn("No pidas rangos", responder("!reglas", db=self.db))
        self.assertEqual(responder("!regla quitar 1", db=self.db, es_staff=True),
                         textos.REGLA_QUITADA.format(texto=originales[0]))
        self.assertEqual(responder("!regla quitar 99", db=self.db, es_staff=True), textos.REGLA_NO_EXISTE)
        self.assertEqual(responder("!regla añadir " + "x" * 201, db=self.db, es_staff=True),
                         textos.REGLA_NO_ANADIDA)
        responder("!regla restaurar", db=self.db, es_staff=True)
        self.assertEqual(normas.lista(self.db), originales)

    def test_reglas_con_enlace(self):
        from bot.nucleo.ajustes import Ajustes
        ajustes = Ajustes(self.db)
        ajustes.poner("normas", "https://altamino.top/blog/normas")
        self.assertIn("Todas las normas: https://altamino.top/blog/normas",
                      responder("!reglas", db=self.db, ajustes=ajustes))

    def test_staff(self):
        class Staff:
            def __init__(self):
                self.req = self

            async def make_async_request(self, metodo, ruta, datos=None):
                lista = {"leaders": [{"nickname": "Mihzuk"}], "curators": [{"nickname": "Steve"}]}
                tipo = ruta.split("type=")[1].split("&")[0]

                class Json:
                    async def json(self):
                        return {"userProfileList": lista.get(tipo, [])}

                return Json()

        texto = asyncio.run(comandos.responder("!staff", contexto(sub_client=Staff())))
        self.assertIn("Líderes: Mihzuk", texto)
        self.assertIn("Curadores: Steve", texto)

    def test_bienvenida_completa(self):
        texto = textos.bienvenida("Alex", ["Respeta", "Sin spam", "Minecraft", "Cuarta"],
                                  "https://ejemplo/normas", ["Mihzuk"], [])
        self.assertIn("1. Respeta", texto)
        self.assertNotIn("Cuarta", texto)
        self.assertIn("Todas las normas: https://ejemplo/normas", texto)
        self.assertIn("Líderes: Mihzuk", texto)
        self.assertNotIn("Curadores", texto)


class TestAgenda(unittest.TestCase):
    def setUp(self):
        tiempo.usar_zona("America/Bogota")
        #el reloj de la base de datos empieza en la hora real (las fechas de !evento son reales)
        #y se puede mover para probar los avisos
        self.ahora = [int(time.time())]
        self.db = nueva_db(reloj=lambda: self.ahora[0])

    def e(self, texto, autor="uid-1", nick="Alex", staff=False, chat="c"):
        return responder(texto, db=self.db, autor_id=autor, autor_nick=nick, es_staff=staff, chat_id=chat)

    def test_leer_cuando(self):
        from datetime import datetime

        from bot.funciones.eventos import agenda
        from bot.nucleo.tiempo import _zona as zona
        ahora = datetime(2026, 11, 29, 12, 0, tzinfo=zona)
        cuando = agenda.leer_cuando("5/12", "18:00", ahora)
        self.assertEqual((cuando.day, cuando.month, cuando.year, cuando.hour), (5, 12, 2026, 18))
        #una fecha que ya pasó este año es la del año que viene
        self.assertEqual(agenda.leer_cuando("1/1", "10:00", ahora).year, 2027)
        for fecha, hora in [("31/2", "10:00"), ("5/12", "25:00"), ("ayer", "10:00"), ("1/1/2020", "10:00")]:
            self.assertIsNone(agenda.leer_cuando(fecha, hora, ahora), (fecha, hora))

    def test_niveles_de_aviso(self):
        from bot.funciones.eventos import agenda
        self.assertEqual(agenda.nivel_de_aviso(100_000, 0), 0)
        self.assertEqual(agenda.nivel_de_aviso(86_400, 0), agenda.AVISO_DIA)
        self.assertEqual(agenda.nivel_de_aviso(3_000, 0), agenda.AVISO_HORA)
        self.assertEqual(agenda.nivel_de_aviso(0, 0), agenda.AVISO_EMPIEZA)

    def test_crear_apuntarse_y_avisos(self):
        from bot.funciones.eventos import agenda
        cuando = self.ahora[0] + 3 * 86400
        evento = agenda.crear(self.db, "123", "c", "Torneo", cuando, "uid-staff")
        self.assertTrue(self.e("!voy").startswith("¡Apuntado/a a Torneo!"))
        self.assertEqual(self.e("!voy"), textos.VOY_YA.format(titulo="Torneo"))
        self.e("!voy 1", autor="uid-2", nick="Steve")
        self.assertEqual(len(agenda.asistentes(self.db, evento.id)), 2)
        self.assertEqual(agenda.avisos_pendientes(self.db), [])
        #un día antes
        self.ahora[0] = cuando - 86400 + 5
        [(avisado, nivel)] = agenda.avisos_pendientes(self.db)
        self.assertEqual((avisado.id, nivel), (evento.id, agenda.AVISO_DIA))
        respuesta = comandos.aviso_evento(self.db, avisado, nivel)
        self.assertEqual(respuesta.menciones, ["uid-1", "uid-2"])
        self.assertIn(estilo.mencion("Steve"), respuesta.texto)
        #no se repite
        self.assertEqual(agenda.avisos_pendientes(self.db), [])
        #si el bot estuvo apagado hasta que empezó, solo va el aviso de empezar
        self.ahora[0] = cuando + 60
        self.assertEqual([n for _, n in agenda.avisos_pendientes(self.db)], [agenda.AVISO_EMPIEZA])

    def test_un_evento_muy_cercano_no_avisa_de_lo_que_ya_paso(self):
        from bot.funciones.eventos import agenda
        agenda.crear(self.db, "123", "c", "Ya casi", self.ahora[0] + 1800, "uid-staff")
        self.assertEqual(agenda.avisos_pendientes(self.db), [])

    def test_comandos_de_staff_y_cancelar(self):
        self.assertEqual(self.e("!evento 5/12 18:00 Torneo"), textos.SOLO_STAFF)
        self.assertIn("Torneo de construcción", self.e("!evento 5/12 18:00 Torneo de construcción", staff=True))
        self.assertEqual(self.e("!evento mañana Torneo", staff=True), textos.EVENTO_FORMATO)
        self.assertIn("Torneo de construcción", self.e("!eventos"))
        self.e("!voy 1")
        cancelado = self.e("!evento borrar 1", staff=True)
        self.assertEqual(cancelado.menciones, ["uid-1"])
        self.assertEqual(self.e("!eventos"), textos.EVENTOS_VACIO)
        self.assertEqual(self.e("!voy 1"), textos.VOY_CUAL)

    def test_novoy(self):
        from bot.funciones.eventos import agenda
        agenda.crear(self.db, "123", "c", "Torneo", self.ahora[0] + 86400 * 2, "uid-staff")
        self.assertEqual(self.e("!novoy"), textos.NOVOY_NO.format(titulo="Torneo"))
        self.e("!voy")
        self.assertEqual(self.e("!novoy"), textos.NOVOY_OK.format(titulo="Torneo"))


class TestUtilidades(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        self.enviados = []
        for uid, nick in (("uid-1", "Alex"), ("uid-2", "Steve")):
            self.db.registrar_mensaje("123", uid, nick)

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


class TestMuro(unittest.TestCase):
    def test_a_cuales_contestar(self):
        from bot.funciones.cuenta import muro
        def c(cid, uid="uid-1"):
            return {"commentId": cid, "author": {"uid": uid, "nickname": "Alex"}}

        db = nueva_db()
        #la primera vez solo se apuntan
        self.assertEqual(muro.a_cuales_contestar(db, "123", [c("a"), c("b")], "uid-bot"), [])
        #del más antiguo al más nuevo, sin los del propio bot ni los ya vistos
        nuevos = muro.a_cuales_contestar(db, "123", [c("e"), c("d", "uid-bot"), c("c"), c("b")], "uid-bot")
        self.assertEqual([x["commentId"] for x in nuevos], ["c", "e"])
        self.assertEqual(muro.a_cuales_contestar(db, "123", [c("e"), c("c")], "uid-bot"), [])
        #como mucho cinco por vuelta
        muchos = [c(f"x{i}") for i in range(9)]
        self.assertEqual(len(muro.a_cuales_contestar(db, "123", muchos, "uid-bot")), muro.MAX_POR_VUELTA)

    def test_las_frases_llevan_el_nombre(self):
        from bot import datos
        for frase in datos.cargar("muro")["respuestas"]:
            self.assertIn("{nombre}", frase)


class TestResumenSemanal(unittest.TestCase):
    def setUp(self):
        tiempo.usar_zona("America/Bogota")
        self.db = nueva_db()

    def r(self, texto, **datos):
        respuesta = responder(texto, db=self.db, **datos)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def test_cuenta_por_semana_y_resume(self):
        from bot.funciones.eventos import resumen
        for _ in range(3):
            resumen.contar_mensaje(self.db, "123", "uid-1", "Alex")
        resumen.contar_mensaje(self.db, "123", "uid-2", "Steve")
        #otra comunidad no cuenta
        resumen.contar_mensaje(self.db, "999", "uid-3", "Zombi")
        datos = resumen.de_la_semana(self.db, "123")
        self.assertEqual([(n, m) for _, n, m in datos.activos], [("Alex", 3), ("Steve", 1)])
        self.assertEqual(datos.mensajes, 4)
        texto = self.r("!resumen")
        self.assertIn("1. Alex — 3 mensajes", texto)
        self.assertIn("4 mensajes", texto)

    def test_vacio_y_solo_staff_elige_el_chat(self):
        from bot.funciones.eventos import resumen
        self.assertEqual(self.r("!resumen"), textos.RESUMEN_VACIO)
        self.assertEqual(self.r("!resumen aquí", chat_id="c"), textos.SOLO_STAFF)
        self.assertEqual(self.r("!resumen aquí", chat_id="c", es_staff=True), textos.RESUMEN_AQUI)
        self.assertEqual(resumen.chat(self.db, "123"), "c")
        self.r("!resumen no", es_staff=True)
        self.assertIsNone(resumen.chat(self.db, "123"))

    def test_se_publica_el_domingo_por_la_tarde_una_vez(self):
        from datetime import datetime

        from bot.funciones.eventos import resumen
        resumen.poner_chat(self.db, "123", "c")
        zona = tiempo.ahora().tzinfo
        sabado = datetime(2026, 12, 5, 21, 0, tzinfo=zona)
        domingo_pronto = datetime(2026, 12, 6, 10, 0, tzinfo=zona)
        domingo_tarde = datetime(2026, 12, 6, 20, 30, tzinfo=zona)
        for momento, esperado in [(sabado, []), (domingo_pronto, []), (domingo_tarde, [("123", "c")]),
                                  (domingo_tarde, [])]:
            with mock.patch("bot.nucleo.tiempo.ahora", return_value=momento):
                self.assertEqual(resumen.toca_publicar(self.db), esperado, momento)

    def test_semana(self):
        from datetime import date

        from bot.funciones.eventos import resumen
        self.assertEqual(resumen.semana(date(2026, 11, 30)), "2026-W49")
        self.assertEqual(resumen.semana(date(2026, 12, 6)), "2026-W49")


class TestLogros(unittest.TestCase):
    def test_catalogo_bien_escrito(self):
        from bot.funciones.comunidad import logros
        claves = [lg.clave for lg in logros.catalogo()]
        self.assertEqual(len(claves), len(set(claves)))
        for logro in logros.catalogo():
            self.assertIn(logro.tipo, logros._MEDIDAS, logro.clave)
            self.assertGreater(logro.meta, 0)

    def test_se_desbloquean_una_vez(self):
        from bot.funciones.comunidad import logros
        db = nueva_db()
        for _ in range(99):
            db.registrar_mensaje("123", "uid-1", "Alex")
        self.assertEqual(logros.revisar(db, "123", "uid-1"), [])
        db.registrar_mensaje("123", "uid-1", "Alex")
        self.assertEqual([lg.clave for lg in logros.revisar(db, "123", "uid-1")], ["charlatan"])
        self.assertEqual(logros.revisar(db, "123", "uid-1"), [])
        db.casar("123", "uid-1", "Alex", "uid-2", "Steve")
        self.assertEqual([lg.clave for lg in logros.revisar(db, "123", "uid-1")], ["enamorado"])
        texto = asyncio.run(comandos.responder("!logros", contexto(db=db, autor_id="uid-1", autor_nick="Alex")))
        self.assertIn("2 de", texto)
        self.assertIn("◆ Charlatán", texto)


class TestJuegosDeMesa(unittest.TestCase):
    def jugadores(self):
        from bot.funciones.mesa.partidas import Jugador
        return [Jugador("uid-1", "Alex"), Jugador("uid-2", "Steve")]

    def test_tres_en_raya(self):
        from bot.funciones.mesa.partidas import TresEnRaya
        p = TresEnRaya(self.jugadores())
        #no es su turno: se ignora
        self.assertIsNone(p.jugar("uid-2", "5"))
        #algo que no es un movimiento: se ignora
        self.assertIsNone(p.jugar("uid-1", "hola"))
        for uid, casilla in [("uid-1", "1"), ("uid-2", "4"), ("uid-1", "2"), ("uid-2", "5")]:
            self.assertTrue(p.jugar(uid, casilla).valida)
        self.assertEqual(p.jugar("uid-1", "4").error, "Esa casilla ya está ocupada.")
        final = p.jugar("uid-1", "3")
        self.assertTrue(final.terminada)
        self.assertEqual(final.ganador.user_id, "uid-1")

    def test_tres_en_raya_empate(self):
        from bot.funciones.mesa.partidas import TresEnRaya
        p = TresEnRaya(self.jugadores())
        jugadas = ["1", "2", "3", "5", "4", "6", "8", "7", "9"]
        for i, casilla in enumerate(jugadas):
            resultado = p.jugar("uid-1" if i % 2 == 0 else "uid-2", casilla)
        self.assertTrue(resultado.terminada)
        self.assertIsNone(resultado.ganador)

    def test_conecta4(self):
        from bot.funciones.mesa.partidas import Conecta4
        p = Conecta4(self.jugadores())
        #Alex en la columna 1, Steve en la 2: Alex hace 4 en vertical
        for _ in range(3):
            p.jugar("uid-1", "1")
            p.jugar("uid-2", "2")
        final = p.jugar("uid-1", "1")
        self.assertEqual(final.ganador.user_id, "uid-1")
        #una diagonal
        p = Conecta4(self.jugadores())
        for col_1, col_2 in [("1", "2"), ("2", "3"), ("3", "4"), ("3", "4"), ("4", "7")]:
            p.jugar("uid-1", col_1)
            p.jugar("uid-2", col_2)
        final = p.jugar("uid-1", "4")
        self.assertEqual(final.ganador.user_id, "uid-1")

    def test_conecta4_columna_llena(self):
        from bot.funciones.mesa.partidas import Conecta4
        p = Conecta4(self.jugadores())
        for i in range(6):
            p.jugar("uid-1" if i % 2 == 0 else "uid-2", "1")
        self.assertEqual(p.jugar("uid-1", "1").error, "Esa columna está llena.")
        self.assertIn("1 2 3 4 5 6 7", p.tablero())

    def test_caducada(self):
        from bot.funciones.mesa.partidas import GestorPartidas, TresEnRaya
        ahora = [1000.0]
        gestor = GestorPartidas()
        partida = TresEnRaya(self.jugadores(), reloj=lambda: ahora[0])
        gestor.empezar("c", partida)
        self.assertEqual(gestor.caducadas(), [])
        ahora[0] += 301
        self.assertEqual(gestor.caducadas(), [("c", partida)])
        self.assertIsNone(gestor.partida("c"))

    def test_jugando_por_privado(self):
        from bot.funciones.mesa.partidas import Domino, GestorPartidas, TresEnRaya
        gestor = GestorPartidas()
        gestor.empezar("c1", TresEnRaya(self.jugadores()))
        self.assertEqual(gestor.jugando_por_privado(), set())
        #el dominó manda las fichas por privado
        gestor.empezar("c2", Domino(self.jugadores()))
        self.assertEqual(gestor.jugando_por_privado(), {"uid-1", "uid-2"})


class TestAjedrez(unittest.TestCase):
    def test_perft(self):
        #la prueba estándar de que las reglas están bien: cuántas partidas posibles hay a cierta
        #profundidad, comparado con números conocidos (posiciones de chessprogramming.org)
        from bot.funciones.mesa.partidas.ajedrez import Posicion, desde_fen, perft
        self.assertEqual([perft(Posicion(), d) for d in (1, 2, 3)], [20, 400, 8902])
        casos = [
            ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", 2, 2039),
            ("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", 3, 2812),
            ("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", 2, 264),
            ("rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", 2, 1486),
        ]
        for fen, profundidad, esperado in casos:
            self.assertEqual(perft(desde_fen(fen), profundidad), esperado, fen)

    def partida(self):
        from bot.funciones.mesa.partidas import Ajedrez, Jugador
        return Ajedrez([Jugador("uid-1", "Alex"), Jugador("uid-2", "Steve")])

    def jugar(self, partida, movimientos):
        resultado = None
        for i, mov in enumerate(movimientos):
            resultado = partida.jugar("uid-1" if i % 2 == 0 else "uid-2", mov)
            self.assertTrue(resultado and resultado.valida, mov)
        return resultado

    def test_mate_pastor(self):
        p = self.partida()
        final = self.jugar(p, ["e2e4", "e7e5", "f1c4", "b8c6", "d1h5", "g8f6", "h5f7"])
        self.assertTrue(final.terminada)
        self.assertEqual(final.ganador.user_id, "uid-1")

    def test_movimientos_que_no_valen(self):
        p = self.partida()
        self.assertIsNone(p.jugar("uid-1", "hola"))
        self.assertIsNone(p.jugar("uid-2", "e7e5"))
        self.assertIn("no hay ninguna pieza tuya", p.jugar("uid-1", "e7e5").error)
        self.assertEqual(p.jugar("uid-1", "e2e5").error, "Ese movimiento no vale.")
        #se aceptan varias formas de escribirlo
        self.assertTrue(p.jugar("uid-1", "E2-E4").valida)

    def test_jaque(self):
        p = self.partida()
        self.jugar(p, ["e2e4", "f7f6", "d1h5"])
        self.assertEqual(p.aviso(), "¡Jaque!")
        self.assertIn("estás en jaque", p.jugar("uid-2", "a7a6").error)

    def test_enroque_al_paso_y_coronacion(self):
        from bot.funciones.mesa.partidas.ajedrez import casilla, desde_fen
        p = self.partida()
        #enroque corto blanco
        p.posicion = desde_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
        self.assertTrue(p.jugar("uid-1", "e1g1").valida)
        self.assertEqual(p.posicion.tablero[casilla("f1")], "R")
        #captura al paso
        p.posicion = desde_fen("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
        p.turno = 0
        self.assertTrue(p.jugar("uid-1", "e5d6").valida)
        self.assertEqual(p.posicion.tablero[casilla("d5")], ".")
        #coronación: sin decir la pieza, dama; con C, caballo
        p.posicion = desde_fen("8/P6k/8/8/8/8/8/4K3 w - - 0 1")
        p.turno = 0
        self.assertTrue(p.jugar("uid-1", "a7a8").valida)
        self.assertEqual(p.posicion.tablero[casilla("a8")], "Q")
        p.posicion = desde_fen("8/P6k/8/8/8/8/8/4K3 w - - 0 1")
        p.turno = 0
        p.jugar("uid-1", "a7a8C")
        self.assertEqual(p.posicion.tablero[casilla("a8")], "N")

    def test_ahogado_es_tablas(self):
        from bot.funciones.mesa.partidas.ajedrez import desde_fen
        p = self.partida()
        p.posicion = desde_fen("7k/8/6Q1/8/8/8/8/K7 w - - 0 1")
        final = p.jugar("uid-1", "g6f7")
        self.assertTrue(final.terminada)
        self.assertIsNone(final.ganador)

    def test_imagen_del_tablero(self):
        p = self.partida()
        self.jugar(p, ["e2e4"])
        self.assertTrue(p.imagen().startswith(b"\xff\xd8"))


class TestDamasYDuelo(unittest.TestCase):
    def jugadores(self):
        from bot.funciones.mesa.partidas import Jugador
        return [Jugador("uid-1", "Alex"), Jugador("uid-2", "Steve")]

    def damas(self, casillas):
        """Unas damas con las piezas que se digan: {"c3": "M", "d4": "m", ...}."""
        from bot.funciones.mesa.partidas import Damas
        from bot.funciones.mesa.partidas.damas import _indice
        p = Damas(self.jugadores())
        p.casillas = ["."] * 64
        for nombre, pieza in casillas.items():
            p.casillas[_indice(nombre)] = pieza
        return p

    def test_salida_y_movimientos_simples(self):
        from bot.funciones.mesa.partidas import Damas
        p = Damas(self.jugadores())
        #7 movimientos posibles al empezar
        self.assertEqual(len(p.legales()), 7)
        self.assertTrue(p.jugar("uid-1", "c3d4").valida)
        #hacia atrás no
        self.assertEqual(p.jugar("uid-2", "f6e7").error, "Ese movimiento no vale.")

    def test_capturar_es_obligatorio_y_en_cadena(self):
        from bot.funciones.mesa.partidas.damas import _indice
        p = self.damas({"c3": "M", "d4": "m", "f6": "m", "a7": "m"})
        self.assertIn("tienes que hacerlo", p.jugar("uid-1", "c3b4").error)
        #si puede seguir capturando, tiene que seguir
        self.assertIn("tienes que hacerlo", p.jugar("uid-1", "c3e5").error)
        resultado = p.jugar("uid-1", "c3e5g7")
        self.assertTrue(resultado.valida)
        self.assertEqual(p.casillas[_indice("d4")], ".")
        self.assertEqual(p.casillas[_indice("f6")], ".")

    def test_corona_y_la_dama_vuela(self):
        from bot.funciones.mesa.partidas.damas import _indice
        p = self.damas({"b6": "M", "h8": "m", "a3": "m"})
        p.jugar("uid-1", "b6c7")
        p.jugar("uid-2", "h8g7")
        p.jugar("uid-1", "c7d8")
        self.assertEqual(p.casillas[_indice("d8")], "D")
        self.assertTrue(p.jugar("uid-2", "a3b2").valida)
        #la dama se mueve varias casillas de una vez
        self.assertTrue(p.jugar("uid-1", "d8h4").valida)

    def test_gana_quien_deja_al_otro_sin_piezas(self):
        p = self.damas({"c3": "M", "d4": "m"})
        final = p.jugar("uid-1", "c3e5")
        self.assertTrue(final.terminada)
        self.assertEqual(final.ganador.user_id, "uid-1")
        #una imagen JPEG empieza siempre por estos dos bytes
        self.assertTrue(p.imagen().startswith(bytes([0xFF, 0xD8])))

    def test_duelo(self):
        import random as azar_mod

        from bot.funciones.mesa.partidas import Duelo
        p = Duelo(self.jugadores(), azar=azar_mod.Random(3))
        self.assertIsNone(p.jugar("uid-1", "hola"))
        self.assertTrue(p.jugar("uid-1", "atacar").valida)
        self.assertLess(p.vida[1], 20)
        self.assertTrue(p.jugar("uid-2", "curar").valida)
        self.assertTrue(p.jugar("uid-1", "defender").valida)
        self.assertIn("Alex", p.tablero())
        #sin pociones no se puede curar
        p.curas[1] = 0
        self.assertEqual(p.jugar("uid-2", "curar").error, "Ya no te quedan pociones de curación.")
        #a fuerza de atacar, alguien gana
        resultado = None
        for _ in range(100):
            resultado = p.jugar(p.jugador_actual.user_id, "atacar")
            if resultado.terminada:
                break
        self.assertTrue(resultado.terminada)
        self.assertIsNotNone(resultado.ganador)

    def test_duelo_con_herramientas(self):
        from bot.funciones.mesa.partidas import Duelo
        db = nueva_db()
        db.craftear("123", "uid-1", {}, None, "pico_hierro")
        db.craftear("123", "uid-1", {}, None, "cana")
        p = Duelo(self.jugadores())
        p.preparar(db, "123")
        self.assertEqual(p.extra, [2, 0])


class TestCasino(unittest.TestCase):
    def setUp(self):
        from bot.funciones.mesa.partidas.blackjack import GestorBlackjack
        self.db = nueva_db()
        self.db.pagar_esmeraldas("123", "uid-1", "Alex", 100)
        self.blackjack = GestorBlackjack()

    def c(self, texto):
        return responder(texto, db=self.db, autor_id="uid-1", autor_nick="Alex", chat_id="c",
                         blackjack=self.blackjack)

    def test_la_casa_gana_un_poco(self):
        from bot.funciones.mesa.partidas import casino
        self.assertTrue(0.8 < casino.esperanza_tragaperras() < 1)
        self.assertTrue(0.5 < casino.esperanza_rasca() < 1)

    def test_tragaperras(self):
        from bot.funciones.mesa.partidas.casino import Tirada
        with mock.patch("bot.funciones.mesa.partidas.casino.tragaperras", return_value=Tirada(["Oro"] * 3, 120)):
            texto = self.c("!tragaperras 10")
        self.assertIn("Ganas 120", texto)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 210)
        self.assertEqual(self.c("!tragaperras 5000"), textos.APUESTA_MALA.format(minimo=5, maximo=1000))
        self.assertEqual(self.c("!tragaperras 999"), textos.SIN_FONDOS.format(cantidad=999))

    def test_rueda_una_vez_al_dia(self):
        self.assertIn("gira la rueda", self.c("!rueda"))
        self.assertGreater(self.db.esmeraldas("123", "uid-1"), 100)
        self.assertTrue(self.c("!rueda").startswith("Ya has girado la rueda hoy"))

    def test_rasca(self):
        with mock.patch("bot.funciones.mesa.partidas.casino.rasca", return_value=0):
            self.assertIn("vacío", self.c("!rasca"))
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 80)

    def test_valor_de_las_manos(self):
        from bot.funciones.mesa.partidas.blackjack import es_blackjack, valor
        self.assertEqual(valor(["A♠", "K♥"]), 21)
        self.assertTrue(es_blackjack(["A♠", "K♥"]))
        self.assertEqual(valor(["A♠", "A♥", "9♦"]), 21)
        self.assertEqual(valor(["K♠", "Q♥", "5♦"]), 25)

    def test_blackjack(self):
        from bot.funciones.casino import comandos as cmd_casino
        #un mazo preparado: el jugador recibe 10 y 6, la banca 10 y 7; al pedir sale un 5 (21)
        mazo = ["5♣", "7♦", "10♥", "6♠", "10♣"]
        with mock.patch.object(self.blackjack._azar, "shuffle", lambda m: m.__init__(mazo)):
            texto = self.c("!blackjack 50")
        self.assertIn("pedir o plantarse", texto)
        self.assertEqual(self.c("!blackjack 10"), textos.BLACKJACK_EN_MARCHA)
        #pedir: 10 + 6 + 5 = 21, se planta solo y gana a 17
        final = cmd_casino.jugar_blackjack(self.db, self.blackjack, "123", "c", "uid-1", "Alex", "pedir")
        self.assertIn("Ganas", final)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 150)
        self.assertIsNone(self.blackjack.activa("c", "uid-1"))
        #un mensaje normal no cuenta como jugada
        self.assertIsNone(cmd_casino.jugar_blackjack(self.db, self.blackjack, "123", "c", "uid-1", "Alex", "pedir"))

    def test_blackjack_pasarse(self):
        from bot.funciones.casino import comandos as cmd_casino
        mazo = ["K♣", "7♦", "10♥", "6♠", "10♣"]
        with mock.patch.object(self.blackjack._azar, "shuffle", lambda m: m.__init__(mazo)):
            self.c("!blackjack 50")
        final = cmd_casino.jugar_blackjack(self.db, self.blackjack, "123", "c", "uid-1", "Alex", "pido")
        self.assertIn("Gana Bigotes", final)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 50)


class TestJuegosDeChat(unittest.TestCase):
    def test_trivia_por_categorias(self):
        from bot.funciones.juegos.trivia import CATEGORIAS, PREGUNTAS
        self.assertGreaterEqual(len(PREGUNTAS), 100)
        for categoria in ("mobs", "bloques", "mundo", "redstone", "crafteo", "historia"):
            self.assertIn(categoria, CATEGORIAS)
        trivia = GestorTrivia()
        texto = responder("!trivia redstone", trivia=trivia, chat_id="c")
        preguntas_redstone = {p for p, _, _ in CATEGORIAS["redstone"]}
        self.assertIn(trivia.activa("c").pregunta, preguntas_redstone)
        self.assertIn(trivia.activa("c").pregunta, texto)
        self.assertTrue(responder("!trivia pociones", trivia=GestorTrivia(), chat_id="d").startswith("No conozco"))

    def test_que_prefieres(self):
        from bot import datos
        encuestas = GestorEncuestas()
        texto = responder("!queprefieres", encuestas=encuestas, chat_id="c")
        encuesta = encuestas.activa("c")
        self.assertEqual(len(encuesta.opciones), 2)
        self.assertIn(encuesta.opciones[0], texto)
        self.assertTrue(all(len(d) == 2 for d in datos.cargar("dilemas")["dilemas"]))

    def test_palabra_encadenada(self):
        from bot.funciones.juegos import comandos as cmd_juegos
        from bot.funciones.mesa.partidas.encadenada import GestorEncadenada
        gestor = GestorEncadenada()
        responder("!encadenada", encadenadas=gestor, chat_id="c")
        activa = gestor.activa("c")
        letra = activa.letra
        #una palabra que no empieza por la letra no cuenta (es un mensaje normal)
        otra = "z" if letra != "z" else "y"
        self.assertIsNone(cmd_juegos.jugar_encadenada(gestor, "c", "uid-1", "Alex", otra + "orro"))
        respuesta = cmd_juegos.jugar_encadenada(gestor, "c", "uid-1", "Alex", letra + "aaaas")
        self.assertIn("Alex", respuesta)
        #el mismo no puede jugar dos veces seguidas
        self.assertEqual(cmd_juegos.jugar_encadenada(gestor, "c", "uid-1", "Alex", "saco"), textos.ENCADENADA_MISMO)
        self.assertIn("Steve", cmd_juegos.jugar_encadenada(gestor, "c", "uid-2", "Steve", "Sombrero"))
        #repetida no vale
        activa.palabra = "trass"
        activa.ultimo_id = "uid-2"
        self.assertEqual(cmd_juegos.jugar_encadenada(gestor, "c", "uid-1", "Alex", "sombrero"),
                         textos.ENCADENADA_REPETIDA)
        #al acabar el tiempo gana el último que acertó
        activa.ultima -= 61
        [(chat, terminada)] = gestor.caducadas()
        self.assertIn("gana Steve", cmd_juegos.fin_encadenada(terminada))


class TestDomino(unittest.TestCase):
    def partida(self, manos=None, mesa=None, pozo=None):
        import random as azar_mod

        from bot.funciones.mesa.partidas import Domino, Jugador
        p = Domino([Jugador("uid-1", "Alex"), Jugador("uid-2", "Steve")], azar=azar_mod.Random(1))
        if manos is not None:
            p.manos = manos
        if mesa is not None:
            p.mesa = mesa
        if pozo is not None:
            p.pozo = pozo
        return p

    def test_reparto(self):
        p = self.partida()
        self.assertEqual([len(m) for m in p.manos], [7, 7])
        self.assertEqual(len(p.pozo), 14)
        fichas = p.manos[0] + p.manos[1] + p.pozo
        self.assertEqual(len(set(fichas)), 28)
        self.assertIn("Tus fichas de dominó", p.privado(p.jugadores[0]))

    def test_poner_y_lados(self):
        p = self.partida(manos=[[(3, 5), (5, 6), (0, 0)], [(1, 1), (2, 3)]], mesa=[], pozo=[(4, 4)])
        self.assertTrue(p.jugar("uid-1", "3-5").valida)
        self.assertEqual(p.extremos, (3, 5))
        #Steve: su 2-3 encaja por la izquierda
        self.assertTrue(p.jugar("uid-2", "2-3").valida)
        self.assertEqual(p.mesa, [(2, 3), (3, 5)])
        self.assertEqual(p.jugar("uid-1", "0-0").error, "La ficha [0|0] no encaja en ningún extremo.")
        self.assertEqual(p.jugar("uid-1", "1-1").error, "No tienes la ficha [1|1].")
        self.assertTrue(p.jugar("uid-1", "6-5 derecha").valida)
        self.assertEqual(p.mesa[-1], (5, 6))

    def test_encaja_por_los_dos_lados(self):
        p = self.partida(manos=[[(3, 5)], [(1, 1)]], mesa=[(5, 2), (2, 3)], pozo=[])
        self.assertIn("di cuál", p.jugar("uid-1", "3-5").error)
        final = p.jugar("uid-1", "3-5 izquierda")
        self.assertEqual(p.mesa[0], (3, 5))
        self.assertTrue(final.terminada)
        self.assertEqual(final.ganador.user_id, "uid-1")

    def test_robar_y_pasar(self):
        p = self.partida(manos=[[(0, 0)], [(6, 6)]], mesa=[(3, 4)], pozo=[(4, 5)])
        self.assertEqual(p.jugar("uid-1", "pasar").error, "Aún quedan fichas en el pozo: escribe robar.")
        #robar no pasa el turno
        self.assertTrue(p.jugar("uid-1", "robar").valida)
        self.assertEqual(p.jugador_actual.user_id, "uid-1")
        self.assertEqual(p.jugar("uid-1", "robar").error, "Tienes alguna ficha que encaja: no hace falta robar.")
        self.assertTrue(p.jugar("uid-1", "4-5").valida)

    def test_partida_cerrada(self):
        p = self.partida(manos=[[(0, 1)], [(6, 6)]], mesa=[(3, 4)], pozo=[])
        self.assertTrue(p.jugar("uid-1", "pasar").valida)
        final = p.jugar("uid-2", "pasar")
        self.assertTrue(final.terminada)
        #gana quien tiene menos puntos
        self.assertEqual(final.ganador.user_id, "uid-1")


class TestOchoLoco(unittest.TestCase):
    def partida(self, manos, mesa, palo=None, mazo=None):
        import random as azar_mod

        from bot.funciones.mesa.partidas import Jugador, OchoLoco
        p = OchoLoco([Jugador("uid-1", "Alex"), Jugador("uid-2", "Steve")], azar=azar_mod.Random(2))
        p.manos, p.mesa, p.palo = manos, mesa, palo or mesa[1]
        if mazo is not None:
            p.mazo = mazo
        return p

    def test_leer_cartas(self):
        from bot.funciones.mesa.partidas.ocholoco import leer_carta
        self.assertEqual(leer_carta("7c"), (("7", "c"), None))
        self.assertEqual(leer_carta("10 picas"), (("10", "p"), None))
        self.assertEqual(leer_carta("J♥"), (("J", "c"), None))
        self.assertEqual(leer_carta("8p c"), (("8", "p"), "c"))
        for malo in ("hola", "7x", "11c", "8p xx"):
            self.assertIsNone(leer_carta(malo), malo)

    def test_reparto_sin_ocho_en_la_mesa(self):
        import random as azar_mod

        from bot.funciones.mesa.partidas import Jugador, OchoLoco
        for semilla in range(30):
            p = OchoLoco([Jugador("a", "A"), Jugador("b", "B")], azar=azar_mod.Random(semilla))
            self.assertNotEqual(p.mesa[0], "8")
            self.assertEqual([len(m) for m in p.manos], [7, 7])
            self.assertEqual(len(p.mazo) + 14 + 1, 52)

    def test_jugar(self):
        p = self.partida([[("7", "c"), ("2", "p"), ("8", "t")], [("7", "p"), ("K", "d")]], ("4", "c"))
        self.assertIn("no vale", p.jugar("uid-1", "2p").error)
        self.assertTrue(p.jugar("uid-1", "7c").valida)
        #mismo número
        self.assertTrue(p.jugar("uid-2", "7p").valida)
        #el 8 pide palo
        self.assertIn("elige palo", p.jugar("uid-1", "8t").error)
        self.assertTrue(p.jugar("uid-1", "8t d").valida)
        self.assertEqual(p.palo, "d")
        final = p.jugar("uid-2", "kd")
        self.assertTrue(final.terminada)
        self.assertEqual(final.ganador.user_id, "uid-2")

    def test_robar_y_pasar(self):
        p = self.partida([[("2", "p"), ("3", "p")], [("9", "t")]], ("5", "c"), mazo=[("5", "t")])
        self.assertEqual(p.jugar("uid-1", "pasar").error, "Aún quedan cartas: escribe robar.")
        self.assertTrue(p.jugar("uid-1", "robar").valida)
        self.assertEqual(p.jugador_actual.user_id, "uid-1")
        self.assertTrue(p.jugar("uid-1", "5t").valida)
        self.assertIn("Tus cartas del ocho loco", p.privado(p.jugadores[0]))


class TestRetos(unittest.TestCase):
    def setUp(self):
        from bot.funciones.mesa.partidas import GestorPartidas
        from bot.funciones.mesa.partidas.ahorcado import GestorAhorcado
        self.db = nueva_db()
        self.partidas = GestorPartidas()
        self.ahorcados = GestorAhorcado()
        for uid, nick in (("uid-1", "Alex"), ("uid-2", "Steve")):
            self.db.registrar_mensaje("123", uid, nick)
            self.db.pagar_esmeraldas("123", uid, nick, 100)

    def m(self, texto, autor="uid-1", nick="Alex", menciones=()):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, chat_id="c", bot_id="uid-bot",
                       menciones=list(menciones), partidas=self.partidas, ahorcados=self.ahorcados)
        respuesta = comandos.responder(texto, ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def mover(self, autor, texto):
        from bot.funciones.mesa import comandos as mesa
        return mesa.jugar_mensaje(self.db, self.partidas, "123", "c", autor, texto)

    def test_reto_con_apuesta_y_victoria(self):
        reto = self.m("!reto 3raya @Steve 40", menciones=["uid-2"])
        self.assertEqual(reto.menciones, ["uid-2"])
        #solo el retado puede aceptar
        self.assertEqual(self.m("!acepto"), textos.SIN_RETO)
        turno = self.m("!acepto", autor="uid-2", nick="Steve")
        self.assertEqual(turno.menciones, ["uid-1"])
        #se cobra la apuesta a los dos al empezar
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 60)
        self.assertEqual(self.db.esmeraldas("123", "uid-2"), 60)
        for autor, casilla in [("uid-1", "1"), ("uid-2", "4"), ("uid-1", "2"), ("uid-2", "5")]:
            self.mover(autor, casilla)
        final = self.mover("uid-1", "3")
        self.assertIn("Gana Alex", final)
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 140)
        self.assertEqual(self.db.esmeraldas("123", "uid-2"), 60)
        self.assertIsNone(self.partidas.partida("c"))

    def test_rendirse_y_casos_que_no_valen(self):
        self.assertEqual(self.m("!reto parchis @Steve", menciones=["uid-2"]), textos.RETO_JUEGO_NO)
        self.assertEqual(self.m("!reto 3raya @Alex", menciones=["uid-1"]), textos.RETO_A_TI_MISMO)
        self.assertEqual(self.m("!reto 3raya @Steve 500", menciones=["uid-2"]),
                         textos.RETO_SIN_FONDOS.format(apuesta=500))
        self.m("!reto conecta4 @Steve 10", menciones=["uid-2"])
        self.assertEqual(self.m("!reto 3raya @Steve", menciones=["uid-2"]), textos.RETO_OCUPADO)
        self.m("!acepto", autor="uid-2", nick="Steve")
        self.assertIn("Steve se rinde", self.m("!rendirse", autor="uid-2", nick="Steve"))
        self.assertEqual(self.db.esmeraldas("123", "uid-1"), 110)

    def test_rechazo(self):
        self.m("!reto 3raya @Steve", menciones=["uid-2"])
        self.assertEqual(self.m("!rechazo", autor="uid-2", nick="Steve"), textos.RETO_RECHAZADO)
        self.assertFalse(self.partidas.ocupado("c"))

    def test_ahorcado(self):
        from bot.funciones.mesa import comandos as mesa
        self.m("!ahorcado")
        activa = self.ahorcados.activa("c")
        letra = next(c for c in activa.palabra if c.isalpha())
        self.assertIn("¡Bien!", mesa.letra_ahorcado(self.ahorcados, "c", "Alex", letra.upper()))
        self.assertIn("ya se probó", mesa.letra_ahorcado(self.ahorcados, "c", "Alex", letra))
        #un mensaje normal no cuenta
        self.assertIsNone(mesa.letra_ahorcado(self.ahorcados, "c", "Alex", "hola"))
        self.assertIn("lo ha resuelto", self.m(f"!resolver {activa.palabra}", autor="uid-2", nick="Steve"))
        self.assertIsNone(self.ahorcados.activa("c"))

    def test_ahorcado_sin_vidas(self):
        self.m("!ahorcado")
        activa = self.ahorcados.activa("c")
        for _ in range(6):
            texto = self.m("!resolver nadadenada")
        self.assertIn("Sin vidas", texto)
        self.assertIn(activa.palabra.upper(), texto)

    def test_palabras_del_ahorcado(self):
        from bot import datos
        palabras = datos.cargar("palabras")["ahorcado"]
        self.assertEqual(len(palabras), len(set(palabras)))
        self.assertTrue(all(p.isalpha() and p == p.lower() for p in palabras))


class TestCopias(unittest.TestCase):
    def test_una_copia_al_dia_y_solo_las_ultimas(self):
        import sqlite3

        from bot.nucleo import copias
        with tempfile.TemporaryDirectory() as carpeta:
            db = nueva_db()
            db.registrar_mensaje("123", "uid-1", "Alex")
            ruta = copias.copia_de_hoy(db, carpeta, "2026-11-01", guardar=3)
            self.assertTrue(ruta.endswith("bot-2026-11-01.db"))
            #la copia es una base de datos completa
            con = sqlite3.connect(ruta)
            self.assertEqual(con.execute("SELECT nickname FROM usuarios").fetchone()[0], "Alex")
            con.close()
            #el mismo día no se repite
            self.assertIsNone(copias.copia_de_hoy(db, carpeta, "2026-11-01", guardar=3))
            for dia in ("2026-11-02", "2026-11-03", "2026-11-04"):
                copias.copia_de_hoy(db, carpeta, dia, guardar=3)
            self.assertEqual(sorted(os.listdir(carpeta)),
                             ["bot-2026-11-02.db", "bot-2026-11-03.db", "bot-2026-11-04.db"])

    def test_la_carpeta_va_junto_a_la_base_de_datos(self):
        from bot.nucleo import copias
        self.assertEqual(copias.carpeta_de_copias(os.path.join("datos", "bot.nucleo.db")),
                         os.path.join(os.path.abspath("datos"), "copias"))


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


class TestLegibilidad(unittest.TestCase):
    def test_destaca_comandos_y_numeros(self):
        self.assertEqual(estilo.destacar("Escribe !diario y gana 120 esmeraldas"),
                         "Escribe 「!diario」 y gana 𝟏𝟐𝟎 esmeraldas")
        self.assertEqual(estilo.destacar("Tienes 1.000 (50 %)"), "Tienes 𝟏.𝟎𝟎𝟎 (𝟓𝟎 %)")
        #los números de un comando no se tocan
        self.assertEqual(estilo.destacar("!votar 2"), "「!votar」 𝟐")
        self.assertEqual(estilo.destacar("!8ball pregunta"), "「!8ball」 pregunta")

    def test_lo_que_no_se_toca(self):
        for texto in ("¡Hola!", "a las 18:00", "el 5/12", "mc.ejemplo.com:25565", "https://a.com/x?id=12",
                      "Steve123", "v1.20"):
            self.assertEqual(estilo.destacar(texto), texto)

    def test_compacta_los_huecos(self):
        lineas = ["", "[CB]Título", "[C]", "", estilo.SEPARADOR, "[C]", "texto", "", ""]
        self.assertEqual(estilo.compactar(lineas), ["[CB]Título", estilo.SEPARADOR, "texto"])

    def test_parte_los_mensajes_largos(self):
        corto = "\n".join(f"[C]línea {i}" for i in range(5))
        self.assertEqual(estilo.partir(corto, 18), [corto])
        largo = "\n".join([*(f"[C]línea {i}" for i in range(12)), estilo.SEPARADOR,
                           *(f"[C]otra {i}" for i in range(12))])
        trozos = estilo.partir(largo, 18)
        self.assertEqual(len(trozos), 2)
        #corta por la sección y no deja el separador colgando al final
        self.assertTrue(trozos[1].startswith("[C]otra 0"))
        self.assertFalse(estilo.es_separador(trozos[0].split("\n")[-1]))
        #nada se pierde
        self.assertEqual(sum(t.count("línea") + t.count("otra") for t in trozos), 24)
        #las líneas largas cuentan como varias en el móvil
        self.assertEqual(estilo.lineas_en_pantalla("[C]" + "x" * 70), 3)
        self.assertEqual(estilo.partir(largo, 0), [largo])
