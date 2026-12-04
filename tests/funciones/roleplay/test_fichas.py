"""Pruebas de las fichas de rol (!ficha)."""

import asyncio
import unittest

from bot import comandos, textos
from bot.funciones.roleplay import fichas
from tests.ayudantes import contexto, nueva_db, tearDownModule  # noqa: F401


class TestFichas(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()

    def pedir(self, texto, autor="uid-steve", nick="Steve", menciones=None):
        ctx = contexto(db=self.db, autor_id=autor, autor_nick=nick, texto=texto, menciones=menciones or [])
        respuesta = comandos.responder(texto, ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def test_crear_editar_ver_y_borrar(self):
        self.assertIn("Aún no tienes fichas", self.pedir("!ficha"))
        self.assertIn("ya tiene ficha", self.pedir("!ficha nueva Lord   Bigotes"))
        self.assertEqual(self.pedir("!ficha nueva lord bigotes"), textos.FICHA_REPETIDA)
        texto = self.pedir("!ficha editar Lord Bigotes | Raza: gato | Edad: 3 | Poder: ronronear: mucho")
        self.assertIn("◆ Raza — gato", texto)
        self.assertIn("◆ Poder — ronronear: mucho", texto)
        #un dato por línea; «Edad:» sin nada lo quita, y las tildes y mayúsculas no importan
        self.pedir("!ficha editar LORD BIGOTES\nraza: gato montés\nEdad:\nHistoria: nació en una mina")
        ficha = fichas.buscar(self.db, "123", "lord bigotes")
        self.assertEqual(ficha.campos, [("Raza", "gato montés"), ("Poder", "ronronear: mucho"),
                                        ("Historia", "nació en una mina")])
        texto = self.pedir("!ficha Lord Bigotes")
        self.assertIn("ʟᴏʀᴅ ʙɪɢᴏᴛᴇꜱ", texto)  #el título va en versalitas
        self.assertIn("Steve", texto)
        self.assertIn("Lord Bigotes", self.pedir("!ficha"))
        self.assertIn("borrada", self.pedir("!ficha borrar lord bigotes"))
        self.assertEqual(self.pedir("!ficha Lord Bigotes"), textos.FICHA_NO_EXISTE)

    def test_limites_y_formatos(self):
        self.assertEqual(self.pedir("!ficha nueva " + "x" * 41), textos.FICHA_LARGA.format(maximo=40))
        for i in range(fichas.MAX_FICHAS):
            self.assertIsNone(fichas.crear(self.db, "123", "uid-steve", f"Personaje {i}"))
        self.assertIn("Ya tienes 5 fichas", self.pedir("!ficha nueva Otro"))
        self.assertEqual(self.pedir("!ficha nueva"), textos.FICHA_FORMATO)
        self.assertEqual(self.pedir("!ficha borrar"), textos.FICHA_FORMATO)
        self.assertEqual(self.pedir("!ficha editar Personaje 0"), textos.FICHA_CAMPOS_MAL)
        self.assertEqual(self.pedir("!ficha editar Personaje 0 | sin dos puntos"), textos.FICHA_CAMPOS_MAL)
        self.assertEqual(self.pedir("!ficha editar Nadie | Raza: gato"), textos.FICHA_NO_ES_TUYA)
        self.assertEqual(self.pedir("!ficha borrar Nadie"), textos.FICHA_NO_ES_TUYA)
        cambios = [(f"Dato {i}", "si") for i in range(fichas.MAX_CAMPOS + 3)]
        self.assertEqual(len(fichas.editar(self.db, "123", "uid-steve", "Personaje 0", cambios).campos),
                         fichas.MAX_CAMPOS)
        self.assertIn("Aún sin datos", self.pedir("!ficha Personaje 1"))

    def test_las_de_otros(self):
        fichas.crear(self.db, "123", "uid-alex", "Lord Bigotes")
        fichas.editar(self.db, "123", "uid-alex", "Lord Bigotes", [("Raza", "lince")])
        self.db.registrar_mensaje("123", "uid-alex", "Alex")
        #se ve la de otro; si tienes una con el mismo nombre, sale la tuya
        self.assertIn("lince", self.pedir("!ficha lord bigotes"))
        fichas.crear(self.db, "123", "uid-steve", "Lord Bigotes")
        self.assertIn("Aún sin datos", self.pedir("!ficha lord bigotes"))
        otro = self.pedir("!ficha lord bigotes", autor="uid-otro", nick="Otro")
        self.assertIn("lince", otro)
        self.assertIn("Alex", otro)
        #no se edita ni se borra la de otro
        self.assertIsNone(fichas.editar(self.db, "123", "uid-otro", "Lord Bigotes", [("Raza", "perro")]))
        self.assertIn("aún no tiene fichas", self.pedir("!ficha @Nadie", menciones=["uid-nadie"]))
        self.assertIn("Lord Bigotes", self.pedir("!ficha @Alex", menciones=["uid-alex"]))
        #cada comunidad tiene las suyas
        self.assertIsNone(fichas.buscar(self.db, "150", "Lord Bigotes"))


if __name__ == "__main__":
    unittest.main()
