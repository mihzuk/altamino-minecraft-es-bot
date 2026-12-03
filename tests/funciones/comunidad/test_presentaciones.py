"""Pruebas del flujo de blogs nuevos a partir del esquema de una presentación."""

import asyncio
import contextlib
import unittest
import unittest.mock as mock
from types import SimpleNamespace

from bot import comandos, textos
from bot.comandos.base import Respuesta, separar
from bot.funciones.comunidad import presentaciones
from bot.funciones.utilidades import ia
from bot.nucleo.ajustes import Ajustes
from tests.ayudantes import contexto, nueva_db, tearDownModule  # noqa: F401

TAG = "https://aminoapps.com/c/comunidad/tag/presentacion"
FOTO = "https://img.ejemplo/bigotes.jpg"


class PeticionesIA:
    def __init__(self, respuesta="TÍTULO: Bigotes\nCONTENIDO:\n[CU]¡Hola, comunidad!"):
        self.respuesta = respuesta
        self.recibidas = []

    async def __call__(self, url, cabeceras, cuerpo):
        self.recibidas.append((url, cabeceras, cuerpo))
        return 200, {"choices": [{"message": {"content": self.respuesta}}]}


class ClienteEnlaces:
    def __init__(self, com_id="123"):
        self.com_id = com_id
        self.enlaces = []

    async def get_from_link(self, enlace):
        self.enlaces.append(enlace)
        return SimpleNamespace(objectId="blog-origen", comId=self.com_id)


class TestPresentaciones(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        self.addCleanup(self.db.cerrar)
        self.ajustes = Ajustes(self.db)
        self.ajustes.poner("ia", "si")
        self.ajustes.poner("tag-presentacion", TAG)
        self.peticiones = PeticionesIA()
        self.cerebro = ia.IA("clave-de-prueba", "https://ia.ejemplo/chat", pedir=self.peticiones)
        self.cliente = ClienteEnlaces()
        self.ctx = contexto(
            self.db,
            autor_id="staff-1",
            autor_nick="Staff",
            com_id="123",
            chat_id="chat-staff",
            es_staff=True,
            ajustes=self.ajustes,
            ia=self.cerebro,
            cliente=self.cliente,
            sub_client=object(),
            foto_bot=FOTO,
        )
        self.blog_origen = {
            "blogId": "blog-origen",
            "ndcId": "123",
            "title": "Presentación de Mika",
            "content": "[CU]Sobre mí\nNombre: Mika\nAfición: construir casas",
            "mediaList": [{"url": "https://img.ejemplo/privada.jpg"}],
        }

    def pedir(self, texto):
        respuesta = comandos.responder(texto, self.ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    @contextlib.contextmanager
    def amino(self, publicar=None, subir=None):
        """AltAmino de mentira: lee el blog de origen, no descarga fotos y sube dos imágenes."""
        async def leer_blog(_sub_client, _com_id, blog_id):
            self.assertEqual(blog_id, "blog-origen")
            return self.blog_origen

        async def descargar_foto(_url):
            return None

        publicar = publicar or mock.AsyncMock(return_value="blog-nuevo")
        subir = subir or mock.AsyncMock(side_effect=["https://img/1.jpg", "https://img/2.jpg"])
        ruta = "bot.funciones.comunidad.comandos"
        with mock.patch(f"{ruta}.api.leer_blog", new=leer_blog), \
                mock.patch(f"{ruta}.fotos.descargar_foto", new=descargar_foto), \
                mock.patch(f"{ruta}.api.publicar_blog_con_imagenes", new=publicar), \
                mock.patch(f"{ruta}.api.subir_imagen", new=subir):
            yield publicar

    def test_el_esquema_omite_respuestas_y_conserva_campos(self):
        esquema = presentaciones.esquema_publicacion(self.blog_origen["content"])

        self.assertIn("[CU][encabezado]", esquema)
        self.assertIn("Nombre: [respuesta omitida]", esquema)
        self.assertIn("Afición: [respuesta omitida]", esquema)
        self.assertNotIn("Mika", esquema)
        self.assertNotIn("casas", esquema)

    def test_preparar_solo_muestra_preview_y_publicar_crea_blog_nuevo(self):
        with self.amino() as publicar:
            respuesta = self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen")

            self.assertIsInstance(respuesta, Respuesta)
            #la maqueta de las imágenes va en el mismo mensaje (un JPEG)
            self.assertTrue(respuesta.imagen.startswith(b"\xff\xd8"))
            self.assertIn("Vista previa", respuesta.texto)
            self.assertIn("Bigotes", respuesta.texto)
            self.assertIn("publicar", respuesta.texto)
            publicar.assert_not_called()
            mensajes = self.peticiones.recibidas[0][2]["messages"]
            self.assertEqual([mensaje["role"] for mensaje in mensajes], ["system", "user"])
            self.assertIn("Nombre: [respuesta omitida]", mensajes[-1]["content"])
            self.assertNotIn("Mika", mensajes[-1]["content"])
            self.assertNotIn("img.ejemplo", mensajes[-1]["content"])

            publicado = self.pedir("!presentacion publicar")

        self.assertIn("blog nuevo", publicado)
        publicar.assert_awaited_once_with(
            self.ctx.sub_client, "123", "Bigotes",
            "[IMG=bigotes]\n[IMG=separador1]\n[CU]¡Hola, comunidad!\n[IMG=separador2]",
            [("bigotes", FOTO), ("separador1", "https://img/1.jpg"), ("separador2", "https://img/2.jpg")],
        )
        self.assertIsNone(self.db.ajuste("presentacion-publicacion:123"))

    def test_preparar_sin_enlace_lee_el_tag_de_presentacion(self):
        with self.amino():
            respuesta = self.pedir("!presentación preparar")

        self.assertIsInstance(respuesta, Respuesta)
        self.assertEqual(self.cliente.enlaces, [TAG])

    def test_sin_tag_ni_enlace_explica_que_falta(self):
        self.ajustes.quitar("tag-presentacion")
        self.assertEqual(self.pedir("!presentacion preparar"), textos.PRESENTACION_SIN_TAG)
        self.assertEqual(self.cliente.enlaces, [])

    def test_sin_foto_de_perfil_publica_solo_los_separadores(self):
        self.ctx.foto_bot = None
        with self.amino() as publicar:
            self.pedir("!presentacion preparar")
            self.pedir("!presentacion publicar")

        texto, imagenes = publicar.await_args.args[3:]
        self.assertNotIn("[IMG=bigotes]", texto)
        self.assertEqual([clave for clave, _ in imagenes], ["separador1", "separador2"])

    def test_si_fallan_las_imagenes_no_publica_nada(self):
        with self.amino(subir=mock.AsyncMock(side_effect=OSError("caído"))) as publicar:
            self.pedir("!presentacion preparar")
            self.assertEqual(self.pedir("!presentacion publicar"), textos.PRESENTACION_IMAGENES_ERROR)

        publicar.assert_not_called()
        #sigue pendiente: se puede volver a intentar
        self.assertEqual(presentaciones.cargar(self.db, "123").estado, "pendiente")

    def test_la_ia_no_puede_poner_imagenes(self):
        self.assertIsNone(presentaciones.analizar_respuesta("TÍTULO: Hola\nCONTENIDO:\n[IMG=otra] texto"))

    def test_los_comandos_se_reconocen_con_tildes(self):
        self.assertEqual(separar("!Presentación ver"), ("presentacion", ["ver"]))
        self.assertEqual(separar("!año"), ("año", []))

    def test_no_publica_sin_aprobacion_y_rechaza_otras_comunidades(self):
        with self.amino() as publicar:
            self.assertEqual(self.pedir("!presentacion publicar"), textos.PRESENTACION_SIN_BORRADOR)
            self.assertEqual(self.cliente.enlaces, [])

            self.cliente.com_id = "999"
            self.assertEqual(
                self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen"),
                textos.PRESENTACION_OTRA_COMUNIDAD,
            )
            publicar.assert_not_called()

    def test_requiere_staff_y_guarda_un_borrador_antes_de_publicar(self):
        self.ctx.es_staff = False
        self.assertEqual(
            self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen"),
            textos.SOLO_STAFF,
        )
        self.assertEqual(self.cliente.enlaces, [])

    def test_no_reintenta_una_publicacion_de_resultado_incierto(self):
        publicar = mock.AsyncMock(side_effect=TimeoutError("sin respuesta del servidor"))
        with self.amino(publicar=publicar):
            self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen")
            self.assertEqual(self.pedir("!presentacion publicar"), textos.PRESENTACION_RESULTADO_INCIERTO)
            self.assertEqual(self.pedir("!presentacion publicar"), textos.PRESENTACION_RESULTADO_INCIERTO)
            self.assertEqual(publicar.await_count, 1)
            self.assertEqual(
                self.pedir("!presentacion cancelar"),
                textos.PRESENTACION_CANCELAR_CONFIRMAR,
            )
            self.assertEqual(self.pedir("!presentacion cancelar confirmar"), textos.PRESENTACION_CANCELADA)


if __name__ == "__main__":
    unittest.main()
