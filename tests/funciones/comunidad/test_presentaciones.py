"""Pruebas del flujo de blogs nuevos a partir del esquema de una presentación."""

import asyncio
import unittest
import unittest.mock as mock
from types import SimpleNamespace

from bot import comandos, textos
from bot.funciones.comunidad import presentaciones
from bot.funciones.utilidades import ia
from bot.nucleo.ajustes import Ajustes
from tests.ayudantes import contexto, nueva_db, tearDownModule  # noqa: F401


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
        self.ajustes.poner("tag-presentacion", "https://aminoapps.com/c/comunidad/tag/presentacion")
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

    def test_el_esquema_omite_respuestas_y_conserva_campos(self):
        esquema = presentaciones.esquema_publicacion(self.blog_origen["content"])

        self.assertIn("[CU][encabezado]", esquema)
        self.assertIn("Nombre: [respuesta omitida]", esquema)
        self.assertIn("Afición: [respuesta omitida]", esquema)
        self.assertNotIn("Mika", esquema)
        self.assertNotIn("casas", esquema)

    def test_preparar_solo_muestra_preview_y_publicar_crea_blog_nuevo(self):
        publicaciones = []

        async def leer_blog(_sub_client, _com_id, blog_id):
            self.assertEqual(blog_id, "blog-origen")
            return self.blog_origen

        async def publicar_blog(_sub_client, _com_id, titulo, contenido):
            publicaciones.append((titulo, contenido))
            return "blog-nuevo"

        with mock.patch("bot.funciones.comunidad.comandos.api.leer_blog", new=leer_blog), \
                mock.patch("bot.funciones.comunidad.comandos.api.publicar_blog", new=publicar_blog):
            preview = self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen")

            self.assertIn("Vista previa", preview)
            self.assertIn("Bigotes", preview)
            self.assertIn("publicar", preview)
            self.assertEqual(publicaciones, [])
            solicitud = self.peticiones.recibidas[0][2]
            mensajes = solicitud["messages"]
            self.assertEqual([mensaje["role"] for mensaje in mensajes], ["system", "user"])
            self.assertIn("Nombre: [respuesta omitida]", mensajes[-1]["content"])
            self.assertNotIn("Mika", mensajes[-1]["content"])
            self.assertNotIn("img.ejemplo", mensajes[-1]["content"])

            publicado = self.pedir("!presentacion publicar")

        self.assertIn("blog nuevo", publicado)
        self.assertEqual(publicaciones, [("Bigotes", "[CU]¡Hola, comunidad!")])
        self.assertIsNone(self.db.ajuste("presentacion-publicacion:123"))

    def test_no_publica_sin_aprobacion_y_rechaza_otras_comunidades(self):
        with mock.patch("bot.funciones.comunidad.comandos.api.leer_blog") as leer, \
                mock.patch("bot.funciones.comunidad.comandos.api.publicar_blog") as publicar:
            self.assertEqual(self.pedir("!presentacion publicar"), textos.PRESENTACION_SIN_BORRADOR)
            self.assertEqual(self.cliente.enlaces, [])
            leer.assert_not_called()
            publicar.assert_not_called()

            self.cliente.com_id = "999"
            self.assertEqual(
                self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen"),
                textos.PRESENTACION_OTRA_COMUNIDAD,
            )
            leer.assert_not_called()
            publicar.assert_not_called()

    def test_requiere_staff_y_guarda_un_borrador_antes_de_publicar(self):
        self.ctx.es_staff = False
        self.assertEqual(
            self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen"),
            textos.SOLO_STAFF,
        )
        self.assertEqual(self.cliente.enlaces, [])

    def test_no_reintenta_una_publicacion_de_resultado_incierto(self):
        async def leer_blog(_sub_client, _com_id, _blog_id):
            return self.blog_origen

        publicar = mock.AsyncMock(side_effect=TimeoutError("sin respuesta del servidor"))
        with mock.patch("bot.funciones.comunidad.comandos.api.leer_blog", new=leer_blog), \
                mock.patch("bot.funciones.comunidad.comandos.api.publicar_blog", new=publicar):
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
