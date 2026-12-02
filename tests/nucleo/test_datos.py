"""Pruebas: los datos de cada tema (bot/datos/temas/) y la plantilla para crear temas nuevos."""

import json
import os
import unittest

from bot import datos
from bot.comandos.base import COMANDOS
from bot.funciones.roleplay import comandos as roleplay
from tests.ayudantes import tearDownModule  # noqa: F401

#lo que tiene que traer cada tema (y la plantilla, que es de donde se copian)
ARCHIVOS = ("tema.json", "trivia.json", "curiosidades.json", "consejos.json", "dilemas.json",
            "palabras.json", "reglas.json", "muro.json", "juegos.json", "roleplay.json",
            "personalidad.txt")
CARPETAS = [*datos.temas(), "_plantilla"]


def de(carpeta: str, nombre: str):
    """Un archivo de ese tema exactamente (sin coger el de otro si falta)."""
    with open(os.path.join(datos.CARPETA_TEMAS, carpeta, nombre), encoding="utf-8") as f:
        return json.load(f) if nombre.endswith(".json") else f.read()


class TestDatos(unittest.TestCase):
    """Si alguien añade una pregunta o una frase con un fallo, o un tema al que le falta algo,
    estas pruebas lo dicen antes de que llegue al chat."""

    def test_hay_temas(self):
        for tema in ("minecraft", "sonic", "generico"):
            self.assertIn(tema, datos.temas())
        self.assertNotIn("_plantilla", datos.temas())

    def test_cada_tema_trae_todos_sus_archivos(self):
        for carpeta in CARPETAS:
            for archivo in ARCHIVOS:
                with self.subTest(tema=carpeta, archivo=archivo):
                    self.assertTrue(os.path.isfile(os.path.join(datos.CARPETA_TEMAS, carpeta, archivo)))

    def test_tema_json(self):
        for carpeta in CARPETAS:
            with self.subTest(tema=carpeta):
                info = de(carpeta, "tema.json")
                self.assertTrue(info["nombre"])
                self.assertIsInstance(info.get("mundos", []), list)
                moneda = info.get("moneda")
                if moneda:
                    self.assertEqual(set(moneda), {"singular", "plural", "masculina"})
                    #la moneda no puede llamarse como un comando (!monedas ya es del staff)
                    self.assertNotIn(moneda["plural"], COMANDOS)
                    self.assertEqual(info["alias"].get(moneda["plural"]), "esmeraldas")
                for alias, comando in info.get("alias", {}).items():
                    self.assertNotIn(alias, COMANDOS)
                    self.assertIn(comando, COMANDOS)

    def test_trivia(self):
        for carpeta in CARPETAS:
            vistas = set()
            for p in de(carpeta, "trivia.json")["preguntas"]:
                with self.subTest(tema=carpeta, pregunta=p.get("pregunta")):
                    self.assertEqual(set(p), {"categoria", "pregunta", "correcta", "incorrectas"})
                    self.assertEqual(len(p["incorrectas"]), 3)
                    self.assertNotIn(p["correcta"], p["incorrectas"])
                    self.assertEqual(len(set(p["incorrectas"])), 3)
                    self.assertNotIn(p["pregunta"], vistas, "pregunta repetida")
                    vistas.add(p["pregunta"])

    def test_listas_de_frases(self):
        for carpeta in CARPETAS:
            with self.subTest(tema=carpeta):
                self.assertTrue(all(isinstance(c, str) and c for c in de(carpeta, "curiosidades.json")["curiosidades"]))
                self.assertTrue(de(carpeta, "consejos.json")["consejos"])
                self.assertTrue(de(carpeta, "reglas.json")["reglas"])
                self.assertTrue(all(len(par) == 2 for par in de(carpeta, "dilemas.json")["dilemas"]))
                palabras = de(carpeta, "palabras.json")["ahorcado"]
                self.assertTrue(palabras)
                self.assertFalse([p for p in palabras if " " in p or not p.isalpha()])
                self.assertTrue(all("{nombre}" in r for r in de(carpeta, "muro.json")["respuestas"]))
                self.assertTrue(de(carpeta, "personalidad.txt").strip())

    def test_roleplay(self):
        for carpeta in CARPETAS:
            rp = de(carpeta, "roleplay.json")
            with self.subTest(tema=carpeta):
                #las mismas acciones que el tema de siempre: son comandos que existen en todas
                self.assertEqual(set(rp["con_mencion"]), set(roleplay.CON_MENCION))
                self.assertEqual(set(rp["sin_mencion"]), set(roleplay.SIN_MENCION))
                for nombre, accion in rp["con_mencion"].items():
                    for frase in accion["frases"]:
                        self.assertIn("{de}", frase, nombre)
                        self.assertIn("{para}", frase, nombre)
                for nombre, accion in rp["sin_mencion"].items():
                    for frase in accion["frases"]:
                        self.assertIn("{de}", frase, nombre)
                        self.assertNotIn("{para}", frase, nombre)
                self.assertTrue(all("{de}" in f for f in rp["a_bigotes"]))

    def test_juegos(self):
        for carpeta in CARPETAS:
            j = de(carpeta, "juegos.json")
            with self.subTest(tema=carpeta):
                self.assertTrue(j["respuestas_8ball"])
                self.assertTrue(all(p["peso"] > 0 for p in j["premios_ruleta"]))
                #las frases del ship van de mayor a menor y la última empieza en 0
                desdes = [f["desde"] for f in j["frases_ship"]]
                self.assertEqual(desdes, sorted(desdes, reverse=True))
                self.assertEqual(desdes[-1], 0)
                self.assertTrue(all("{mascota}" in f and "{nombre}" in f for f in j["acciones_mascota"]))

    def test_jefes(self):
        from bot.dibujo.escenas import ESCENAS
        from bot.funciones.coleccion import coleccion
        claves = set()
        for carpeta in CARPETAS:
            if not datos.tiene(carpeta, "jefes.json"):
                continue
            for j in de(carpeta, "jefes.json")["jefes"]:
                with self.subTest(tema=carpeta, jefe=j.get("clave")):
                    for campo in ("nombre", "aparece", "contraataque", "huye", "vencido"):
                        self.assertTrue(j[campo])
                    self.assertTrue(j["vida"] > 0 and j["premio"] > 0 and j["peso"] > 0)
                    #el paisaje de la tarjeta tiene que existir (o la llanura de siempre)
                    self.assertTrue(j["lugar"] in ESCENAS or j["lugar"] == "llanura", j["lugar"])
                    #la clave, única entre todos los temas: los combates se guardan por ella
                    self.assertNotIn(j["clave"], claves)
                    claves.add(j["clave"])
                    if "dibujo_de" in j:
                        self.assertIn(j["dibujo_de"], coleccion.catalogo())
                    else:
                        self.assertEqual(len(j["dibujo"]), 8)
                        self.assertTrue(all(len(fila) == 8 for fila in j["dibujo"]))
                        letras = {c for fila in j["dibujo"] for c in fila} - {"."}
                        self.assertLessEqual(letras, set(j["colores"]))

    def test_colecciones(self):
        from bot.dibujo.escenas import ESCENAS
        from bot.funciones.coleccion import coleccion
        claves = set()
        for carpeta in CARPETAS:
            if not datos.tiene(carpeta, "mobs.json"):
                continue
            rarezas = set()
            for m in de(carpeta, "mobs.json")["mobs"]:
                with self.subTest(tema=carpeta, mob=m.get("clave")):
                    self.assertTrue(m["nombre"] and m["dato"])
                    self.assertIn(m["rareza"], coleccion.RAREZAS)
                    rarezas.add(m["rareza"])
                    self.assertIn(m["lugar"], coleccion.LUGARES)
                    self.assertTrue(m["lugar"] in ESCENAS or m["lugar"] == "llanura", m["lugar"])
                    self.assertNotIn(m["clave"], claves)
                    claves.add(m["clave"])
                    self.assertEqual(len(m["dibujo"]), 8)
                    self.assertTrue(all(len(fila) == 8 for fila in m["dibujo"]))
                    letras = {c for fila in m["dibujo"] for c in fila} - {"."}
                    self.assertLessEqual(letras, set(m["colores"]))
            #al menos uno de cada rareza: los premios de los jefes son épicos o legendarios
            self.assertEqual(rarezas, set(coleccion.RAREZAS), carpeta)

    def test_si_a_un_tema_le_falta_algo_usa_el_de_siempre(self):
        self.assertEqual(datos.texto("expediciones.json", "sonic"), datos.texto("expediciones.json", "minecraft"))
        self.assertTrue(datos.cargar("logros")["logros"])


if __name__ == "__main__":
    unittest.main()
