"""Pruebas: Encuestas."""

import unittest

from bot import textos
from bot.funciones.eventos.encuestas import GestorEncuestas, elegir_opcion, separar_encuesta
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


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


if __name__ == "__main__":
    unittest.main()
