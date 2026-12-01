"""Pruebas: Borrados."""

import unittest

from bot import textos
from bot.funciones.moderacion.borrados import DURACION, MAX_LARGO, RegistroBorrados
from tests.ayudantes import (
    SubClientRanking,
    responder,
    tearDownModule,  # noqa: F401
    top,
)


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


if __name__ == "__main__":
    unittest.main()
