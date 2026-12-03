"""Pruebas de la sala de proyección, sin AltAmino ni YouTube de verdad."""

import inspect
import unittest
from unittest import mock

from bot import comandos, textos
from bot.funciones.salas import proyeccion, youtube
from bot.funciones.salas.proyeccion import GestorSalas
from bot.funciones.salas.youtube import Video
from bot.nucleo.ajustes import Ajustes
from tests.ayudantes import contexto, nueva_db, tearDownModule  # noqa: F401

NOSTALGIA = Video("AXEkvwCAANo", "nostalgia", 100)
BATERIA = Video("JujV_TmMSfI", "social battery: 0%", 60)
SIN_DURACION = Video("dQw4w9WgXcQ", "sin duración")


class ClienteFalso:
    """Hace de AltAmino: apunta lo que Bigotes le manda."""

    def __init__(self, falla=False):
        self.enviado = []
        self.falla = falla

    def _apuntar(self, *datos):
        if self.falla:
            raise ConnectionError("sin socket")
        self.enviado.append(datos)

    async def start_screening_room(self, chatId, comId):
        self._apuntar("abrir", chatId, comId)

    async def fetch_live_channel(self, chatId, comId):
        self._apuntar("canal", chatId, comId)

    async def set_screening_playlist(self, chatId, comId, videos, index=0, playing=True):
        self._apuntar("lista", chatId, comId, list(videos), index, playing)

    async def join_live_chat(self, chatId, comId=None, as_viewer=False):
        self._apuntar("latido", chatId, comId)

    async def leave_live_chat(self, chatId, comId):
        self._apuntar("salir", chatId, comId)

    def ultima_lista(self):
        return next(d for d in reversed(self.enviado) if d[0] == "lista")


class Reloj:
    def __init__(self):
        self.ahora = 1000.0

    def __call__(self):
        return self.ahora


async def sin_esperar(_segundos):
    return None


class TestGestorSalas(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.reloj = Reloj()
        self.gestor = GestorSalas(reloj=self.reloj, dormir=sin_esperar)
        self.cliente = ClienteFalso()

    async def abrir(self):
        return await self.gestor.abrir(self.cliente, "302", "chat-1", "uid-steve")

    async def test_abrir_manda_lo_mismo_que_la_app(self):
        sala = await self.abrir()
        self.assertEqual([d[0] for d in self.cliente.enviado], ["abrir", "canal"])
        self.assertEqual(self.cliente.enviado[0], ("abrir", "chat-1", 302))
        self.assertIs(await self.abrir(), sala)
        self.assertEqual(len(self.cliente.enviado), 2)

    async def test_el_primer_video_suena_y_los_demas_van_a_la_cola(self):
        sala = await self.abrir()
        self.assertEqual(await self.gestor.poner(self.cliente, sala, NOSTALGIA), 0)
        self.assertEqual(await self.gestor.poner(self.cliente, sala, BATERIA), 1)
        _, chat, com, videos, indice, sonando = self.cliente.ultima_lista()
        self.assertEqual((chat, com, indice, sonando), ("chat-1", 302, 0, True))
        self.assertEqual(videos, [(NOSTALGIA.id, NOSTALGIA.titulo), (BATERIA.id, BATERIA.titulo)])

    async def test_saltar_pausar_y_reanudar(self):
        sala = await self.abrir()
        await self.gestor.poner(self.cliente, sala, NOSTALGIA)
        await self.gestor.poner(self.cliente, sala, BATERIA)
        self.assertEqual(await self.gestor.saltar(self.cliente, sala), BATERIA)
        self.assertEqual(self.cliente.ultima_lista()[4], 1)
        self.assertIsNone(await self.gestor.saltar(self.cliente, sala))
        self.assertTrue(await self.gestor.pausar(self.cliente, sala))
        self.assertFalse(self.cliente.ultima_lista()[5])
        self.assertFalse(await self.gestor.pausar(self.cliente, sala))
        self.assertTrue(await self.gestor.reanudar(self.cliente, sala))
        self.assertTrue(self.cliente.ultima_lista()[5])
        self.assertFalse(await self.gestor.reanudar(self.cliente, sala))

    async def test_pasa_solo_al_siguiente_al_acabar(self):
        sala = await self.abrir()
        await self.gestor.poner(self.cliente, sala, NOSTALGIA)
        await self.gestor.poner(self.cliente, sala, BATERIA)
        self.reloj.ahora += NOSTALGIA.duracion
        self.assertEqual(await self.gestor.mantener(self.cliente), [])
        self.reloj.ahora += proyeccion.MARGEN_FIN
        self.assertEqual(await self.gestor.mantener(self.cliente), [(sala, BATERIA)])
        self.assertEqual(sala.actual(), BATERIA)

    async def test_la_pausa_no_cuenta_para_acabar(self):
        sala = await self.abrir()
        await self.gestor.poner(self.cliente, sala, NOSTALGIA)
        await self.gestor.poner(self.cliente, sala, BATERIA)
        self.reloj.ahora += 50
        await self.gestor.pausar(self.cliente, sala)
        self.reloj.ahora += 500
        await self.gestor.reanudar(self.cliente, sala)
        self.assertEqual(await self.gestor.mantener(self.cliente), [])
        self.reloj.ahora += 50 + proyeccion.MARGEN_FIN
        self.assertEqual(await self.gestor.mantener(self.cliente), [(sala, BATERIA)])

    async def test_al_acabar_la_cola_el_siguiente_suena_al_momento(self):
        sala = await self.abrir()
        await self.gestor.poner(self.cliente, sala, BATERIA)
        self.reloj.ahora += BATERIA.duracion + proyeccion.MARGEN_FIN
        self.assertEqual(await self.gestor.mantener(self.cliente), [])
        self.assertTrue(sala.parada)
        self.assertEqual(await self.gestor.poner(self.cliente, sala, NOSTALGIA), 0)
        self.assertEqual(sala.actual(), NOSTALGIA)
        self.assertEqual(self.cliente.ultima_lista()[4], 1)

    async def test_sin_duracion_no_salta_solo(self):
        sala = await self.abrir()
        await self.gestor.poner(self.cliente, sala, SIN_DURACION)
        await self.gestor.poner(self.cliente, sala, BATERIA)
        self.reloj.ahora += 100000
        self.assertEqual(await self.gestor.mantener(self.cliente), [])

    async def test_latido_para_seguir_en_la_sala(self):
        await self.abrir()
        await self.gestor.mantener(self.cliente)
        self.assertNotIn("latido", [d[0] for d in self.cliente.enviado])
        self.reloj.ahora += proyeccion.LATIDO
        await self.gestor.mantener(self.cliente)
        self.assertEqual(self.cliente.enviado[-1], ("latido", "chat-1", 302))

    async def test_cola_llena(self):
        sala = await self.abrir()
        for _ in range(proyeccion.MAXIMO_COLA):
            self.assertIsNotNone(await self.gestor.poner(self.cliente, sala, BATERIA))
        self.assertIsNone(await self.gestor.poner(self.cliente, sala, BATERIA))
        #los ya vistos dejan sitio
        await self.gestor.saltar(self.cliente, sala)
        self.assertIsNotNone(await self.gestor.poner(self.cliente, sala, NOSTALGIA))

    async def test_cerrar(self):
        await self.abrir()
        self.assertTrue(await self.gestor.cerrar(self.cliente, "chat-1"))
        self.assertEqual(self.cliente.enviado[-1], ("salir", "chat-1", 302))
        self.assertIsNone(self.gestor.de("chat-1"))
        self.assertFalse(await self.gestor.cerrar(self.cliente, "chat-1"))


class TestYoutube(unittest.IsolatedAsyncioTestCase):
    def test_id_de_enlace(self):
        for enlace in ("https://youtu.be/AXEkvwCAANo", "https://www.youtube.com/watch?v=AXEkvwCAANo&t=3",
                       "https://m.youtube.com/watch?feature=share&v=AXEkvwCAANo", "youtube.com/shorts/AXEkvwCAANo"):
            self.assertEqual(youtube.id_de_enlace(enlace), "AXEkvwCAANo", enlace)
        self.assertIsNone(youtube.id_de_enlace("nostalgia minecraft"))

    def test_de_resultado(self):
        busqueda = {"entries": [{"id": "AXEkvwCAANo", "title": "  nostalgia  ", "duration": 99.6}]}
        self.assertEqual(youtube.de_resultado(busqueda), Video("AXEkvwCAANo", "nostalgia", 99))
        self.assertIsNone(youtube.de_resultado({"entries": []}))
        self.assertIsNone(youtube.de_resultado({"id": "corto"}))
        self.assertIsNone(youtube.de_resultado(None))
        largo = youtube.de_resultado({"id": "AXEkvwCAANo", "title": "a" * 200})
        self.assertEqual(len(largo.titulo), youtube.MAXIMO_TITULO)
        self.assertIsNone(largo.duracion)

    async def test_enlace_vale_aunque_youtube_no_conteste(self):
        with mock.patch("yt_dlp.YoutubeDL", side_effect=RuntimeError("bloqueado")):
            video = await youtube.buscar("https://youtu.be/AXEkvwCAANo")
            self.assertEqual(video, Video("AXEkvwCAANo", youtube.SIN_TITULO))
            self.assertIsNone(await youtube.buscar("nostalgia"))
        self.assertIsNone(await youtube.buscar("   "))


class TestComandos(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = nueva_db()
        self.ajustes = Ajustes(self.db)
        self.cliente = ClienteFalso()
        self.salas = GestorSalas(dormir=sin_esperar)
        self.encontrado = NOSTALGIA
        buscar = mock.patch.object(youtube, "buscar", side_effect=self.buscar)
        buscar.start()
        self.addCleanup(buscar.stop)

    async def buscar(self, consulta):
        return self.encontrado

    async def responder(self, texto, **datos):
        valores = {"db": self.db, "ajustes": self.ajustes, "salas": self.salas, "cliente": self.cliente,
                   "chat_id": "chat-1", "com_id": "302"}
        valores.update(datos)
        respuesta = comandos.responder(texto, contexto(**valores))
        return await respuesta if inspect.isawaitable(respuesta) else respuesta

    async def test_viene_apagada(self):
        self.assertEqual(await self.responder("!poner nostalgia"), textos.SALAS_APAGADAS)
        self.assertEqual(self.cliente.enviado, [])

    async def test_poner_abre_la_sala_y_hace_cola(self):
        self.ajustes.poner("salas", "si")
        self.assertEqual(await self.responder("!poner nostalgia"), textos.PONER_YA.format(titulo="nostalgia"))
        self.encontrado = BATERIA
        self.assertEqual(await self.responder("!poner bateria"),
                         textos.PONER_EN_COLA.format(titulo=BATERIA.titulo, delante=1))
        cola = await self.responder("!cola")
        self.assertIn("nostalgia", cola)
        self.assertIn(BATERIA.titulo, cola)
        self.assertEqual(await self.responder("!siguiente"), textos.SALTAR_OK.format(titulo=BATERIA.titulo))
        self.assertEqual(await self.responder("!siguiente"), textos.SALTAR_NADA)
        self.assertEqual(await self.responder("!pausa"), textos.PAUSA_OK)
        self.assertEqual(await self.responder("!reanudar"), textos.REANUDAR_OK)

    async def test_poner_sin_nada_o_sin_resultados(self):
        self.ajustes.poner("salas", "si")
        self.assertEqual(await self.responder("!poner"), textos.PONER_USO)
        self.encontrado = None
        self.assertEqual(await self.responder("!poner asdfgh"), textos.PONER_BUSCANDO_NADA)
        self.assertIsNone(self.salas.de("chat-1"))

    async def test_proyectar_abre_y_cerrar_solo_quien_abrio_o_el_staff(self):
        self.ajustes.poner("salas", "si")
        self.assertEqual(await self.responder("!proyectar"), textos.SALA_ABIERTA)
        self.assertEqual(await self.responder("!proyectar"), textos.SALA_YA_ABIERTA)
        self.assertEqual(await self.responder("!proyectar cerrar", autor_id="otro"), textos.SALA_CERRAR_NO)
        self.assertEqual(await self.responder("!proyectar cerrar", autor_id="otro", es_staff=True),
                         textos.SALA_CERRADA)
        self.assertEqual(await self.responder("!proyectar cerrar"), textos.SALA_NO_ABIERTA)

    async def test_sin_sala_abierta(self):
        self.ajustes.poner("salas", "si")
        for texto in ("!cola", "!siguiente", "!pausa", "!reanudar"):
            self.assertEqual(await self.responder(texto), textos.SALA_NO_ABIERTA, texto)

    def test_no_pisa_comandos_de_otras_areas(self):
        #!saltar es una acción del roleplay; la sala usa !siguiente
        self.assertEqual(comandos.COMANDOS["saltar"].accion.__module__, "bot.funciones.roleplay.comandos")
        self.assertEqual(comandos.COMANDOS["siguiente"].accion.__module__, "bot.funciones.salas.comandos")

    def test_un_nombre_repetido_no_se_registra(self):
        with self.assertRaises(ValueError):
            comandos.comando("poner")(lambda ctx: "otro")
        self.assertEqual(comandos.COMANDOS["poner"].accion.__module__, "bot.funciones.salas.comandos")

    async def test_si_altamino_falla(self):
        self.ajustes.poner("salas", "si")
        self.cliente.falla = True
        self.assertEqual(await self.responder("!proyectar"), textos.SALAS_SIN_CONEXION)
        self.assertEqual(await self.responder("!poner nostalgia"), textos.SALAS_SIN_CONEXION)
