"""Pruebas: los temas de cada comunidad (Minecraft, Sonic): moneda, palabras, comandos y datos."""

import asyncio
import unittest

from bot import datos, textos
from bot.funciones.ayuda import textos as textos_ayuda
from bot.funciones.ayuda import tutorial
from bot.funciones.cuenta import blog
from bot.nucleo import temas
from bot.nucleo.ajustes import Ajustes
from bot.nucleo.temas import MINECRAFT, SONIC
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class PruebasMoneda(unittest.TestCase):
    def test_anillos_con_el_genero_bien_puesto(self):
        casos = {
            "Te llevas 250 esmeraldas.": "Te llevas 250 anillos.",
            "Las esmeraldas ganadas se pagan.": "Los anillos ganados se pagan.",
            "todas tus esmeraldas": "todos tus anillos",
            "unas 50 esmeraldas": "unos 50 anillos",
            "por cada esmeralda apostada": "por cada anillo apostado",
            "Una esmeralda.": "Un anillo.",
            "Cuántas esmeraldas tienes": "Cuántos anillos tienes",
            "ESMERALDAS": "ANILLOS",
        }
        for texto, esperado in casos.items():
            self.assertEqual(SONIC.adaptar(texto), esperado)

    def test_los_comandos_de_la_moneda_tambien(self):
        self.assertEqual(SONIC.adaptar("!esmeraldas y !top-esmeraldas"), "!anillos y !top-anillos")

    def test_palabras_de_su_mundo_pero_no_los_comandos(self):
        self.assertEqual(SONIC.adaptar("Un dato de Minecraft y un creeper; !creeper sigue"),
                         "Un dato de Sonic y un badnik; !creeper sigue")
        self.assertEqual(SONIC.adaptar("Los Creepers"), "Los Badniks")

    def test_minecraft_no_cambia_nada(self):
        texto = "Las esmeraldas ganadas de Minecraft y un creeper"
        self.assertEqual(MINECRAFT.adaptar(texto), texto)


class PruebasAjusteTema(unittest.TestCase):
    def setUp(self):
        self.ajustes = Ajustes(nueva_db())

    def test_por_defecto_minecraft(self):
        self.assertIs(temas.de(self.ajustes.de("150")), MINECRAFT)
        self.assertIs(temas.de(None), MINECRAFT)

    def test_cada_comunidad_el_suyo(self):
        self.assertEqual(self.ajustes.de("150").poner("tema", "Sonic"), "sonic")
        self.assertIs(temas.de(self.ajustes.de("150")), SONIC)
        self.assertIs(temas.de(self.ajustes.de("302")), MINECRAFT)

    def test_solo_temas_que_existen(self):
        self.assertIsNone(self.ajustes.de("150").poner("tema", "pokemon"))


class PruebasComandosPorTema(unittest.TestCase):
    def test_lo_de_minecraft_no_esta_en_sonic(self):
        self.assertEqual(responder("!nether 800 64 -240", tema=SONIC), textos.NO_EN_ESTA_COMUNIDAD)
        self.assertEqual(responder("!minar", tema=SONIC), textos.NO_EN_ESTA_COMUNIDAD)
        self.assertNotEqual(responder("!nether 800 64 -240"), textos.NO_EN_ESTA_COMUNIDAD)

    def test_anillos_es_esmeraldas(self):
        db = nueva_db()
        self.assertEqual(asyncio.run(responder("!anillos", db=db, tema=SONIC)),
                         asyncio.run(responder("!esmeraldas", db=db)))
        #en Minecraft, !anillos no es nada
        self.assertIsNone(responder("!anillos", db=db))

    def test_la_ayuda_solo_ensena_lo_que_hay(self):
        ayuda = responder("!ayuda", tema=SONIC)
        self.assertNotIn("coleccion", ayuda)
        self.assertIn("coleccion", responder("!ayuda"))
        self.assertEqual(responder("!ayuda-jefes", tema=SONIC), textos.NO_EN_ESTA_COMUNIDAD)
        self.assertEqual(responder("!ayuda nether", tema=SONIC), textos.NO_EN_ESTA_COMUNIDAD)
        #los comandos salen en negrita: se miran por su descripción
        juegos = responder("!ayuda-juegos", tema=SONIC)
        self.assertIn("una pregunta de", juegos)
        self.assertNotIn("dónde poner el portal", juegos)
        self.assertIn("dónde poner el portal", responder("!ayuda-juegos"))

    def test_secciones_y_staff_filtrados(self):
        secciones = textos_ayuda.secciones_de(SONIC)
        self.assertNotIn("jefes", secciones)
        comandos = {fila[0] for _, _, filas in secciones.values() for fila in filas}
        self.assertFalse({"!minar", "!server", "!explorar"} & comandos)
        staff = {fila[0].split(" ")[0] for fila in textos_ayuda.seccion_staff(SONIC)[2]}
        self.assertNotIn("!jefe", staff)
        self.assertIn("!config", staff)

    def test_el_tutorial_sin_pasos_de_minecraft(self):
        db = nueva_db()
        en_sonic = [paso.clave for paso, _ in tutorial.progreso(db, "150", "uid", SONIC)]
        self.assertNotIn("materiales", en_sonic)
        self.assertNotIn("mob", en_sonic)
        self.assertIn("diario", en_sonic)
        self.assertEqual(len(tutorial.progreso(db, "302", "uid")), len(tutorial.PASOS))


class PruebasDatosPorTema(unittest.TestCase):
    def test_sin_carpeta_propia_usa_los_de_siempre(self):
        self.assertEqual(datos.texto("personalidad.txt", "no-existe"), datos.texto("personalidad.txt"))
        self.assertIsNone(MINECRAFT.carpeta)
        self.assertEqual(SONIC.carpeta, "sonic")


class PruebasBlogPorTema(unittest.TestCase):
    def test_el_de_sonic_con_anillos_y_sin_minecraft(self):
        texto = blog.contenido(None, "1.2.0", "", tema=SONIC)
        self.assertNotIn("esmerald", texto.lower())
        self.assertNotIn("Minecraft", texto)
        self.assertNotIn(blog.estilo.titulo_seccion("Jefes"), texto)
        self.assertIn("anillos", texto)


if __name__ == "__main__":
    unittest.main()
