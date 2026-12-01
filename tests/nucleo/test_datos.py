"""Pruebas: Datos."""

import unittest

from tests.ayudantes import tearDownModule  # noqa: F401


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


if __name__ == "__main__":
    unittest.main()
