"""bot/amino/api.py: lo que antes se pedía a mano al servidor ahora pasa por las funciones de zarpa."""

import unittest
from unittest import mock

from zarpa.objects.resp import Blog, MediaObject, Message, Notice

from bot.amino import api

COM = 302


class PruebasApi(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.sub = mock.Mock()

    async def test_subir_imagen(self):
        self.sub.upload_media = mock.AsyncMock(return_value=MediaObject({"mediaValue": "http://img"}))
        self.assertEqual(await api.subir_imagen(self.sub, COM, b"jpg", "image/png"), "http://img")
        self.sub.upload_media.assert_awaited_once_with(b"jpg", "image/png")

    async def test_publicar_blog_con_imagenes(self):
        self.sub.post_blog = mock.AsyncMock(return_value={"blog": {"blogId": "b1"}})
        self.assertEqual(await api.publicar_blog_con_imagenes(self.sub, COM, "Título", "texto", ["http://1", "http://2"]), "b1")
        self.sub.post_blog.assert_awaited_once_with("Título", "texto", images=["http://1", "http://2"])
        self.sub.post_blog.return_value = {}
        self.assertIsNone(await api.publicar_blog_con_imagenes(self.sub, COM, "T", "t", []))

    async def test_blogs_de(self):
        self.sub.get_user_blogs = mock.AsyncMock(return_value=[Blog({"blogId": "b1", "title": "Hola"})])
        self.assertEqual(await api.blogs_de(self.sub, COM, "u1", 5), [{"blogId": "b1", "title": "Hola"}])
        self.sub.get_user_blogs.assert_awaited_once_with("u1", 0, 5)

    async def test_avisos_pendientes_son_diccionarios(self):
        self.sub.get_notices = mock.AsyncMock(return_value=[Notice({"noticeId": "n1", "type": 7})])
        avisos = await api.avisos_pendientes(self.sub, COM)
        self.assertEqual(avisos, [{"noticeId": "n1", "type": 7}])
        self.assertIs(type(avisos[0]), dict)
        self.sub.get_notices.assert_awaited_once_with(1, comId=COM)

    async def test_nota_de_voz(self):
        self.sub.send_voice = mock.AsyncMock(return_value=Message({}))
        await api.enviar_nota_de_voz(self.sub, COM, "c1", b"aac", "m1")
        self.sub.send_voice.assert_awaited_once_with("c1", b"aac", "m1")


if __name__ == "__main__":
    unittest.main()
