"""Pruebas: los temas de cada comunidad (Minecraft, Sonic): moneda, palabras, comandos y datos."""

import asyncio
import unittest

from bot import datos, textos
from bot.comandos.base import COMANDOS, disponible
from bot.funciones.ayuda import secciones, tutorial
from bot.funciones.cuenta import blog
from bot.nucleo import temas
from bot.nucleo.ajustes import Ajustes
from bot.nucleo.temas import MINECRAFT, TEMAS
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)

SONIC = TEMAS["sonic"]
#lo que es solo de Minecraft: si alguien quita el mundo="minecraft" de uno de estos, salta aquí
SOLO_MINECRAFT = {
    "server", "wiki", "nether", "superficie", "creeper", "minar", "pescar", "talar", "granja",
    "plantar", "cosechar", "expedicion", "elegir", "inventario", "bolsa", "vender", "recetas",
    "craftear", "misiones", "mercado", "gatito", "alimentar", "jugar", "cepillar", "novedades",
}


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

    def test_el_generico_usa_el_texto_neutro(self):
        #el código ya es neutro: el genérico solo cambia la moneda
        generico = TEMAS["generico"]
        self.assertEqual(generico.adaptar("un reto creativo"), "un reto creativo")
        self.assertEqual(generico.adaptar("Las esmeraldas ganadas"), "Las croquetas ganadas")
        self.assertEqual(generico.comando("croquetas"), "esmeraldas")

    def test_minecraft_no_cambia_nada(self):
        texto = "Las esmeraldas ganadas de Minecraft y un creeper"
        self.assertEqual(MINECRAFT.adaptar(texto), texto)


class PruebasAjusteTema(unittest.TestCase):
    def setUp(self):
        self.ajustes = Ajustes(nueva_db())

    def test_por_defecto_el_generico(self):
        self.assertIs(temas.de(self.ajustes.de("150")), TEMAS["generico"])
        #sin ajustes (las pruebas de cada comando), el de siempre
        self.assertIs(temas.de(None), MINECRAFT)

    def test_un_tema_que_ya_no_existe_es_el_generico(self):
        self.ajustes.de("150").poner("tema", "sonic")
        self.ajustes._db.guardar_ajuste("config:150:tema", "borrado")
        self.assertIs(temas.de(self.ajustes.de("150")), TEMAS["generico"])

    def test_cada_comunidad_el_suyo(self):
        self.assertEqual(self.ajustes.de("150").poner("tema", "Sonic"), "sonic")
        self.assertIs(temas.de(self.ajustes.de("150")), SONIC)
        self.assertIs(temas.de(self.ajustes.de("302")), TEMAS["generico"])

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
        ayuda = responder("!ayuda", tema=TEMAS["generico"])
        self.assertNotIn("coleccion", ayuda)
        self.assertIn("coleccion", responder("!ayuda"))
        self.assertEqual(responder("!ayuda-jefes", tema=TEMAS["generico"]), textos.NO_EN_ESTA_COMUNIDAD)
        self.assertNotEqual(responder("!ayuda-jefes", tema=SONIC), textos.NO_EN_ESTA_COMUNIDAD)
        self.assertEqual(responder("!ayuda nether", tema=SONIC), textos.NO_EN_ESTA_COMUNIDAD)
        #los comandos salen en negrita: se miran por su descripción
        juegos = responder("!ayuda-juegos", tema=SONIC)
        self.assertIn("preguntas del tema", juegos)
        self.assertNotIn("dónde poner el portal", juegos)
        self.assertIn("dónde poner el portal", responder("!ayuda-juegos"))

    def test_secciones_y_staff_filtrados(self):
        en_sonic = secciones.secciones_de(SONIC)
        #las que se quedan sin comandos no salen
        for vacia in ("bigotes",):
            self.assertNotIn(vacia, en_sonic)
            self.assertIn(vacia, secciones.secciones_de(MINECRAFT))
        comandos = {fila[0] for _, _, filas in en_sonic.values() for fila in filas}
        self.assertFalse({"!minar", "!server", "!granja"} & comandos)
        self.assertIn("!explorar", comandos)
        staff = {fila[0].split(" ")[0] for fila in secciones.seccion_staff(SONIC)[2]}
        self.assertNotIn("!novedades", staff)
        self.assertIn("!config", staff)

    def test_cada_comando_de_minecraft_dice_su_mundo(self):
        for nombre in SOLO_MINECRAFT:
            self.assertEqual(COMANDOS[nombre].mundo, "minecraft", nombre)
            self.assertTrue(disponible(nombre, MINECRAFT))
            self.assertFalse(disponible(nombre, SONIC), nombre)

    def test_lo_que_necesita_datos_esta_si_el_tema_los_trae(self):
        for nombre in ("desafio", "entregar", "entregas", "votarreto"):
            self.assertEqual(COMANDOS[nombre].requiere, "retos")
            for clave in ("minecraft", "sonic", "generico"):
                self.assertTrue(disponible(nombre, TEMAS[clave]), (nombre, clave))
        #un tema sin retos.json no tiene reto semanal
        sin_retos = temas.leer("pokemon", {"nombre": "Pokémon"})
        self.assertFalse(disponible("desafio", sin_retos))

    def test_los_jefes_donde_hay_jefes(self):
        for nombre in ("atacar", "jefe", "top-jefes"):
            self.assertEqual(COMANDOS[nombre].requiere, "jefes")
            self.assertTrue(disponible(nombre, MINECRAFT))
            self.assertTrue(disponible(nombre, SONIC))
            self.assertFalse(disponible(nombre, TEMAS["generico"]))
        self.assertFalse(disponible("top-coleccion", TEMAS["generico"]))

    def test_cada_comunidad_saca_sus_jefes(self):
        import random

        from bot.funciones.jefes import jefes
        azar = random.Random(1)
        self.assertEqual({jefes.elegir(azar, "sonic").tema for _ in range(30)}, {"sonic"})
        self.assertEqual({jefes.elegir(azar).tema for _ in range(30)}, {"minecraft"})
        self.assertEqual(jefes.buscar("metal", "sonic").clave, "metal_sonic")
        self.assertIsNone(jefes.buscar("wither", "sonic"))
        self.assertEqual(jefes.de_tema("generico"), [])

    def test_la_coleccion_donde_hay_coleccion(self):
        for nombre in ("explorar", "coleccion", "mob", "liberar", "intercambiar", "favorito", "adivina",
                       "top-coleccion"):
            self.assertEqual(COMANDOS[nombre].requiere, "mobs", nombre)
            self.assertTrue(disponible(nombre, MINECRAFT))
            self.assertTrue(disponible(nombre, SONIC))
            self.assertFalse(disponible(nombre, TEMAS["generico"]))

    def test_cada_comunidad_con_sus_personajes(self):
        import random

        from bot.funciones.coleccion import coleccion
        azar = random.Random(3)
        self.assertEqual({coleccion.tirar(azar, carpeta="sonic")[0].tema for _ in range(50)}, {"sonic"})
        self.assertEqual({coleccion.tirar(azar)[0].tema for _ in range(50)}, {"minecraft"})
        self.assertEqual(coleccion.buscar("tails", "sonic").clave, "tails")
        self.assertIsNone(coleccion.buscar("creeper", "sonic"))
        self.assertEqual(coleccion.total("sonic"), len(coleccion.de_tema("sonic")))
        self.assertNotEqual(coleccion.total("sonic"), coleccion.total())
        #como premio de un jefe, de rareza épica o más
        self.assertIn(coleccion.tirar(azar, minima="epico", carpeta="sonic")[0].rareza, ("epico", "legendario"))

    def test_completar_la_coleccion_de_sonic(self):
        from bot.funciones.coleccion import coleccion
        db = nueva_db()
        personajes = list(coleccion.de_tema("sonic").values())
        for mob in personajes[:-1]:
            self.assertFalse(coleccion.guardar(db, "150", "uid", mob, False).completada)
        ultimo = coleccion.guardar(db, "150", "uid", personajes[-1], False)
        self.assertTrue(ultimo.completada)
        self.assertEqual(ultimo.distintos, coleccion.total("sonic"))
        self.assertEqual(SONIC.adaptar("Adivina el mob"), "Adivina el personaje")
        self.assertEqual(SONIC.adaptar("!mob creeper"), "!mob tails")

    def test_el_reto_con_los_temas_de_su_comunidad(self):
        from bot.funciones.eventos import retos
        self.assertIn("Sonic en pixel art", retos.temas("sonic"))
        self.assertNotIn("Sonic en pixel art", retos.temas("minecraft"))
        #el código dice «reto creativo» y cada tema le pone su sabor
        self.assertEqual(SONIC.adaptar("un reto creativo"), "un reto de fanart")
        self.assertEqual(MINECRAFT.adaptar("un reto creativo"), "un reto de construcción")
        self.assertEqual(MINECRAFT.adaptar("Artista de la semana"), "Arquitecto de la semana")
        self.assertEqual(SONIC.adaptar("se pone a construir"), "se pone a construir")

    def test_lo_general_esta_en_todas(self):
        for nombre in ("ayuda", "diario", "trivia", "perfil", "config", "gracias", "encuesta"):
            self.assertIsNone(COMANDOS[nombre].mundo)
            self.assertTrue(disponible(nombre, SONIC))
        #los que no son comandos (texto de la ayuda) no se esconden
        self.assertTrue(disponible("!no-existe", SONIC))

    def test_las_normas_de_siempre_son_las_del_tema(self):
        self.assertIn("relacionado con Sonic", responder("!reglas", tema=SONIC))
        self.assertIn("relacionado con Minecraft", responder("!reglas"))
        self.assertIn("relacionado con la comunidad", responder("!reglas", tema=TEMAS["generico"]))

    def test_cada_tema_con_su_trivia(self):
        from bot.funciones.juegos import trivia
        sonic = {p[0] for p in trivia.preguntas("sonic")}
        self.assertIn("¿Qué animal es Tails?", sonic)
        self.assertFalse(sonic & {p[0] for p in trivia.preguntas("minecraft")})
        self.assertIn("personajes", trivia.categorias("sonic"))

    def test_el_tutorial_sin_pasos_de_minecraft(self):
        db = nueva_db()
        en_sonic = [paso.clave for paso, _ in tutorial.progreso(db, "150", "uid", SONIC)]
        self.assertNotIn("materiales", en_sonic)
        self.assertIn("mob", en_sonic)
        self.assertIn("diario", en_sonic)
        self.assertEqual(len(tutorial.progreso(db, "302", "uid")), len(tutorial.PASOS))


class PruebasTemaComoCarpeta(unittest.TestCase):
    def test_los_temas_salen_de_sus_carpetas(self):
        self.assertIn("minecraft", TEMAS)
        self.assertIn("sonic", TEMAS)
        self.assertEqual(SONIC.mundos, frozenset({"sonic"}))
        self.assertEqual(SONIC.comando("anillos"), "esmeraldas")

    def test_un_tema_nuevo_sin_programar(self):
        #lo mismo que leería de bot/datos/pokemon/tema.json
        pokemon = temas.leer("pokemon", {
            "nombre": "Pokémon",
            "moneda": {"singular": "pokécuarto", "plural": "pokécuartos", "masculina": True},
            "palabras": {"Minecraft": "Pokémon"},
        })
        self.assertEqual(pokemon.adaptar("Las esmeraldas de Minecraft"), "Los pokécuartos de Pokémon")
        self.assertEqual(pokemon.mundos, frozenset({"pokemon"}))
        self.assertFalse(disponible("nether", pokemon))
        self.assertTrue(disponible("trivia", pokemon))

    def test_un_tema_puede_incluir_los_comandos_de_otro_mundo(self):
        bedrock = temas.leer("bedrock", {"nombre": "Minecraft Bedrock", "mundos": ["minecraft"]})
        self.assertTrue(disponible("nether", bedrock))


class PruebasDatosPorTema(unittest.TestCase):
    def test_sin_carpeta_propia_usa_los_de_siempre(self):
        self.assertEqual(datos.texto("personalidad.txt", "no-existe"), datos.texto("personalidad.txt"))
        self.assertEqual(MINECRAFT.carpeta, "minecraft")
        self.assertEqual(SONIC.carpeta, "sonic")


class PruebasBlogPorTema(unittest.TestCase):
    def test_el_de_sonic_con_anillos_y_sin_minecraft(self):
        texto = blog.contenido(None, "1.2.0", "", tema=SONIC)
        self.assertNotIn("esmerald", texto.lower())
        self.assertNotIn("Minecraft", texto)
        #los jefes y la colección, con los de Sonic
        self.assertIn(blog.estilo.titulo_seccion("Jefes"), texto)
        self.assertIn(blog.estilo.titulo_seccion("Colección de personajes"), texto)
        self.assertNotIn(blog.estilo.titulo_seccion("Colección de mobs"), texto)
        self.assertIn("anillos", texto)


if __name__ == "__main__":
    unittest.main()
