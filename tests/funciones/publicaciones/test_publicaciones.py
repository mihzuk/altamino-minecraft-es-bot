"""Pruebas de las publicaciones de Bigotes: reconocerlas, no repetirlas y !publicaciones."""

import asyncio
import unittest
import unittest.mock as mock

from bot import comandos, textos
from bot.amino import api
from bot.funciones.comunidad import presentaciones
from bot.funciones.cuenta import blog
from bot.funciones.publicaciones import propias
from tests.ayudantes import RespuestaFalsa, SubClientDeMentira, contexto, nueva_db, tearDownModule  # noqa: F401

BOT = "uid-bot"


def blog_amino(blog_id, titulo, contenido="", autor=BOT):
    return {"blogId": blog_id, "title": titulo, "content": contenido, "author": {"uid": autor}}


class PruebasPropias(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()

    def test_normalizar_ignora_el_formato_de_amino(self):
        self.assertEqual(propias.normalizar("[CB]¡Hola, COMUNIDAD!\n[IMG=1][C]Mira [AQUÍ|ndc://x1]"),
                         "hola comunidad mira aquí")
        self.assertEqual(propias.huella("[C]Hola   mundo"), propias.huella("hola mundo!"))
        self.assertEqual(propias.normalizar(None), "")

    def test_solo_cuenta_los_blogs_de_bigotes_y_reconoce_los_fijos(self):
        presentaciones.apuntar_publicada(self.db, "123", "p1")
        blog.apuntar(self.db, "123", "b1", "texto")
        mias = propias.de_bigotes([
            blog_amino("p1", "Hola"), blog_amino("b1", "Comandos"), blog_amino("x", "Otro"),
            blog_amino("ajeno", "De otro", autor="uid-mika"), {"title": "sin id"},
        ], BOT, propias.tipos_guardados(self.db, "123"))
        self.assertEqual([(p.blog_id, p.tipo) for p in mias],
                         [("p1", propias.PRESENTACION), ("b1", propias.BLOG_COMANDOS), ("x", propias.OTRA)])

    def test_repetida_por_titulo_o_por_texto(self):
        mias = propias.de_bigotes([blog_amino("1", "¡Hola, soy Bigotes!", "[C]Soy un gato")], BOT, {})
        self.assertEqual(propias.repetida(mias, "hola soy bigotes", "otra cosa").blog_id, "1")
        self.assertEqual(propias.repetida(mias, "Título nuevo", "[B]Soy un GATO").blog_id, "1")
        self.assertIsNone(propias.repetida(mias, "Título nuevo", "Texto nuevo"))
        self.assertIsNone(propias.repetida([], "a", "b"))

    def test_olvidar_deja_volver_a_publicar_los_fijos(self):
        presentaciones.apuntar_publicada(self.db, "123", "p1")
        blog.apuntar(self.db, "123", "b1", "texto")
        mias = propias.de_bigotes([blog_amino("p1", "a"), blog_amino("b1", "b"), blog_amino("x", "c")],
                                  BOT, propias.tipos_guardados(self.db, "123"))
        for publicacion in mias:
            propias.olvidar(self.db, "123", publicacion)
        self.assertIsNone(presentaciones.publicada(self.db, "123"))
        self.assertEqual(blog.guardado(self.db, "123"), (None, None))


class SubClientPublicaciones(SubClientDeMentira):
    """AltAmino de mentira: los blogs de Bigotes y borrarlos."""

    def __init__(self, blogs):
        super().__init__()
        self.blogs = blogs
        self.borrados = []
        self.falla_al_borrar = False

    async def make_async_request(self, metodo, ruta, datos=None, **opciones):
        if metodo == "GET" and ruta.startswith("/x123/s/blog?type=user&q=uid-bot"):
            return RespuestaFalsa({"blogList": self.blogs})
        if metodo == "DELETE" and ruta.startswith("/x123/s/blog/"):
            if self.falla_al_borrar:
                raise RuntimeError("AltAmino caído")
            self.borrados.append(ruta.rsplit("/", 1)[1])
            return RespuestaFalsa({"api:statuscode": 0})
        raise AssertionError(f"petición inesperada {metodo} {ruta}")


class PruebasComando(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        self.sub = SubClientPublicaciones([
            blog_amino("p1", "¡Hola, soy Bigotes!"),
            blog_amino("x1", "Un aviso"),
        ])
        presentaciones.apuntar_publicada(self.db, "123", "p1")
        self.ctx = contexto(self.db, es_staff=True, sub_client=self.sub, bot_id=BOT)

    def pedir(self, texto, ctx=None):
        respuesta = comandos.responder(texto, ctx or self.ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def test_lista_lo_que_publico_con_su_tipo_y_enlace(self):
        lista = self.pedir("!publicaciones")
        self.assertIn("1. ¡Hola, soy Bigotes! (mi presentación) [Ver blog|ndc://x123/blog/p1]", lista)
        self.assertIn("2. Un aviso (blog)", lista)

    def test_sin_publicaciones(self):
        self.sub.blogs = []
        self.assertEqual(self.pedir("!publicaciones"), textos.PUBLICACIONES_NINGUNA)

    def test_solo_para_el_staff(self):
        respuesta = self.pedir("!publicaciones", contexto(self.db, sub_client=self.sub, bot_id=BOT))
        self.assertNotIn("Ver blog", respuesta or "")
        self.assertEqual(self.sub.borrados, [])

    def test_borrar_pide_confirmacion_y_luego_borra(self):
        aviso = self.pedir("!publicaciones borrar 2")
        self.assertIn("!publicaciones borrar 2 confirmar", aviso)
        self.assertEqual(self.sub.borrados, [])

        self.assertEqual(self.pedir("!publicaciones borrar 2 confirmar"),
                         textos.PUBLICACION_BORRADA.format(titulo="Un aviso"))
        self.assertEqual(self.sub.borrados, ["x1"])
        #la presentación sigue apuntada: solo se borró el otro
        self.assertEqual(presentaciones.publicada(self.db, "123"), "p1")

    def test_borrar_la_presentacion_deja_presentarse_otra_vez(self):
        self.assertEqual(self.pedir("!publicaciones borrar 1 confirmar"), textos.PUBLICACION_BORRADA_PRESENTACION)
        self.assertIsNone(presentaciones.publicada(self.db, "123"))

    def test_borrar_el_blog_de_comandos_avisa_de_que_vuelve(self):
        blog.apuntar(self.db, "123", "x1", "texto")
        self.assertEqual(self.pedir("!publicaciones borrar 2 confirmar"), textos.PUBLICACION_BORRADA_BLOG_COMANDOS)
        self.assertEqual(blog.guardado(self.db, "123"), (None, None))

    def test_numeros_y_formatos_que_no_valen(self):
        self.assertEqual(self.pedir("!publicaciones borrar 9"), textos.PUBLICACION_NO_EXISTE)
        self.assertEqual(self.pedir("!publicaciones borrar 0 confirmar"), textos.PUBLICACION_NO_EXISTE)
        for mal in ("!publicaciones borrar", "!publicaciones borrar dos", "!publicaciones borrar 1 ya",
                    "!publicaciones quitar 1"):
            self.assertEqual(self.pedir(mal), textos.PUBLICACIONES_USO, mal)
        self.assertEqual(self.sub.borrados, [])

    def test_si_altamino_falla(self):
        self.sub.falla_al_borrar = True
        self.assertEqual(self.pedir("!publicaciones borrar 2 confirmar"), textos.PUBLICACION_NO_BORRADA)
        with mock.patch.object(api, "blogs_de", mock.AsyncMock(side_effect=RuntimeError("caído"))):
            self.assertEqual(self.pedir("!publicaciones"), textos.PUBLICACIONES_ERROR)

    def test_sin_conexion_o_sin_cuenta(self):
        self.assertEqual(self.pedir("!publicaciones", contexto(self.db, es_staff=True, bot_id=BOT)),
                         textos.PUBLICACIONES_SIN_CONEXION)
        sin_cuenta = contexto(self.db, es_staff=True, sub_client=self.sub)
        self.assertEqual(self.pedir("!publicaciones", sin_cuenta), textos.PUBLICACIONES_NINGUNA)


if __name__ == "__main__":
    unittest.main()
