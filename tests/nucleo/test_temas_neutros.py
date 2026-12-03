"""Que en las comunidades que no son de Minecraft (Sonic, el tema genérico...) Bigotes no hable
de Minecraft: ni en sus respuestas, ni en la ayuda, ni en los datos del tema.

Mira solo lo que de verdad puede salir en cada tema: los textos de las áreas que tienen algún
comando allí, la ayuda ya filtrada por el tema (con el detalle de los comandos que hay) y los
datos de su carpeta, todo pasado por tema.adaptar() como al enviarlo.
"""

import importlib
import json
import pkgutil
import re
import unittest
from pathlib import Path

from bot import comandos, datos
from bot.comandos.base import disponible
from bot.funciones import ayuda
from bot.funciones.ayuda import secciones
from bot.funciones.ayuda.textos import DETALLES_AYUDA
from bot.funciones.comunidad import logros
from bot.funciones.economia.reglas_economia import TIENDA
from bot.nucleo import temas

#vocabulario que solo tiene sentido en Minecraft
MINECRAFT = re.compile(
    r"minecraft|creeper|esmeralda|\bnether|enderman|\bender\b|aldean|diamante|obsidiana|redstone|bioma|"
    r"crafte|\bminar\b|\bmina\b|zombi|wither|warden|\bbloques?\b|\bmobs?\b|esqueleto|\bpico\b|lingote|"
    r"antorcha|mojang|herobrine|ajolote|\baldeas?\b|\blava\b|\bjungla\b",
    re.IGNORECASE,
)

#la ayuda se mira aparte, ya filtrada por el tema
AYUDA_COMPLETA = {"SECCIONES_AYUDA", "AYUDA_SECCIONES", "AYUDA", "AYUDA_CON_STAFF", "AYUDA_STAFF",
                  "DETALLES_AYUDA", "SECCION_STAFF"}

#textos de la colección de mobs que no tienen comando propio: en un tema sin colección (sin
#mobs.json) nunca salen
SOLO_CON_COLECCION = {"comunidad.TOP_FILA_COLECCION", "comunidad.TOP_SUBTITULOS", "temporada.MOTIVOS.adivina",
                      "temporada.MOTIVOS.mob_nuevo"}


def _de_comando_oculto(nombre: str, tema: temas.Tema) -> bool:
    """Si una constante es de un comando que no hay en ese tema (CRAFTEAR_OK es de !craftear)."""
    comando = nombre.split("_")[0].lower()
    return comando in comandos.COMANDOS and not disponible(comando, tema)


def _cadenas(valor, ruta: str, salida: list[tuple[str, str]]) -> None:
    if isinstance(valor, str):
        salida.append((ruta, valor))
    elif isinstance(valor, dict):
        for clave, dentro in valor.items():
            _cadenas(dentro, f"{ruta}.{clave}", salida)
    elif isinstance(valor, (list, tuple)):
        for numero, dentro in enumerate(valor):
            _cadenas(dentro, f"{ruta}[{numero}]", salida)


def _areas_con_comandos(tema: temas.Tema) -> set[str]:
    """Las áreas (bot/funciones/<área>) con algún comando disponible en ese tema."""
    return {cmd.accion.__module__.split(".")[2] for nombre, cmd in comandos.COMANDOS.items()
            if cmd.accion.__module__.startswith("bot.funciones.") and disponible(nombre, tema)}


def textos_del_tema(tema: temas.Tema) -> list[tuple[str, str]]:
    """Todo lo que Bigotes puede decir en una comunidad con ese tema: (de dónde sale, texto)."""
    fuentes: list[tuple[str, str]] = []
    areas = _areas_con_comandos(tema) | {"ayuda", "comunidad", "staff", "cuenta"}
    import bot.funciones as funciones
    for modulo in pkgutil.iter_modules(funciones.__path__):
        if modulo.name not in areas:
            continue
        try:
            textos_area = importlib.import_module(f"bot.funciones.{modulo.name}.textos")
        except ModuleNotFoundError:
            continue
        for nombre, valor in vars(textos_area).items():
            if (nombre.startswith("_") or nombre in AYUDA_COMPLETA or callable(valor)
                    or _de_comando_oculto(nombre, tema)):
                continue
            _cadenas(valor, f"{modulo.name}.{nombre}", fuentes)
    if not datos.tiene(tema.carpeta, "mobs.json"):
        fuentes = [(ruta, texto) for ruta, texto in fuentes
                   if not any(ruta == s or ruta.startswith(s + ".") for s in SOLO_CON_COLECCION)]
    #lo que hay en la tienda de esa comunidad (los exclusivos de la colección, solo si hay colección)
    hay_coleccion = datos.tiene(tema.carpeta, "mobs.json")
    for clave, articulo in TIENDA.items():
        if articulo.hay_en(tema) and (hay_coleccion or "colección" not in articulo.se_gana):
            fuentes += [(f"tienda {clave}", articulo.nombre), (f"tienda {clave}", articulo.se_gana)]
    #los logros que se pueden conseguir allí
    for logro in logros.catalogo(tema):
        fuentes += [(f"logro {logro.clave}", logro.nombre), (f"logro {logro.clave}", logro.descripcion)]
    for clave, (titulo, de_que_va, filas) in secciones.secciones_de(tema).items():
        _cadenas([titulo, de_que_va, filas], f"ayuda-{clave}", fuentes)
    for nombre, detalle in DETALLES_AYUDA.items():
        if nombre in comandos.COMANDOS and disponible(nombre, tema):
            fuentes.append((f"ayuda {nombre}", detalle))
    carpeta = Path(datos.__file__).parent / "temas" / tema.carpeta
    for archivo in sorted(carpeta.glob("*")):
        if archivo.name == "tema.json":
            continue
        if archivo.suffix == ".json":
            _cadenas(json.loads(archivo.read_text(encoding="utf-8")), archivo.name, fuentes)
        elif archivo.suffix == ".txt":
            fuentes.append((archivo.name, archivo.read_text(encoding="utf-8")))
    return [(ruta, tema.adaptar(texto)) for ruta, texto in fuentes]


def restos_de_minecraft(tema: temas.Tema) -> list[str]:
    #los nombres de comandos (!mob, !minar) son iguales en todas partes: no cuentan
    return sorted({f"{ruta}: «{m.group(0)}»" for ruta, texto in textos_del_tema(tema)
                   for m in MINECRAFT.finditer(texto) if texto[max(0, m.start() - 1):m.start()] != "!"})


class TestTemasNeutros(unittest.TestCase):
    def test_los_temas_que_no_son_de_minecraft_no_hablan_de_minecraft(self):
        for clave, tema in temas._cargar().items():
            if "minecraft" in tema.mundos:
                continue
            with self.subTest(tema=clave):
                restos = restos_de_minecraft(tema)
                self.assertEqual(restos, [], "\n".join(restos))

    def test_las_expediciones_de_minecraft_no_dan_personajes_de_sonic(self):
        import random

        from bot.funciones.coleccion import coleccion
        de_minecraft = set(coleccion.de_tema().keys())
        azar = random.Random(7)
        #el océano y la cueva los tienen los dos temas
        for lugar in ("oceano", "cueva", "nether"):
            for _ in range(200):
                mob, _brillante = coleccion.tirar_de(lugar, azar)
                self.assertIn(mob.clave, de_minecraft, lugar)
                self.assertEqual(mob.lugar, lugar)

    def test_la_tienda_solo_vende_lo_de_su_mundo(self):
        from bot import textos
        from tests.ayudantes import nueva_db, responder
        sonic = temas.TEMAS["sonic"]
        self.assertNotIn("Nether", responder("!tienda fondos", tema=sonic))
        self.assertIn("Nether", responder("!tienda fondos", tema=temas.MINECRAFT))
        self.assertEqual(responder("!comprar fondo nether", db=nueva_db(), tema=sonic), textos.COMPRAR_FORMATO)
        self.assertNotEqual(responder("!comprar fondo nether", db=nueva_db(), tema=temas.MINECRAFT),
                            textos.COMPRAR_FORMATO)

    def test_el_codigo_es_neutro_y_cada_tema_pone_su_sabor(self):
        neutros = {clave: TIENDA[clave].nombre for clave in ("leyenda", "domador", "marco_diamante", "marco_obsidiana")}
        for nombre in neutros.values():
            self.assertIsNone(MINECRAFT.search(nombre), nombre)
        sonic = temas.TEMAS["sonic"]
        self.assertEqual(temas.MINECRAFT.adaptar(neutros["leyenda"]), "Leyenda del Nether")
        self.assertEqual(temas.MINECRAFT.adaptar(neutros["domador"]), "Domador de creepers")
        self.assertEqual(temas.MINECRAFT.adaptar(neutros["marco_obsidiana"]), "Marco de obsidiana")
        self.assertEqual(sonic.adaptar(neutros["leyenda"]), "Leyenda de Green Hill")
        self.assertEqual(sonic.adaptar(neutros["domador"]), "Domador de badniks")
        self.assertEqual(temas.TEMAS["generico"].adaptar(neutros["leyenda"]), neutros["leyenda"])
        sabio = logros.buscar("sabio")
        self.assertEqual(temas.MINECRAFT.adaptar(sabio.nombre), "Sabio de la aldea")

    def test_el_codigo_es_neutro_sin_parches(self):
        #un tema sin palabras propias (como uno recién creado) no puede enseñar nada de Minecraft:
        #si falla, alguien ha escrito Minecraft en el código en vez de en el tema de Minecraft
        from dataclasses import replace
        sin_parches = replace(temas.TEMAS["generico"], palabras=())
        restos = restos_de_minecraft(sin_parches)
        self.assertEqual(restos, [], "\n".join(restos))
        self.assertNotIn("palabras", json.loads((Path(datos.__file__).parent / "temas" / "generico" / "tema.json")
                                                .read_text(encoding="utf-8")))

    def test_se_compra_por_el_nombre_que_da_el_tema(self):
        from bot import textos
        from tests.ayudantes import nueva_db, responder
        db = nueva_db()
        db.pagar_esmeraldas("123", "uid-steve", "Steve", 5000)
        sonic = temas.TEMAS["sonic"]
        self.assertEqual(responder("!comprar leyenda de green hill", db=db, tema=sonic),
                         textos.COMPRAR_TITULO.format(nombre="Leyenda viviente"))
        self.assertEqual(responder("!comprar domador de creepers", db=db, tema=temas.MINECRAFT),
                         textos.COMPRAR_TITULO.format(nombre="Domador de monstruos"))

    def test_cada_comunidad_tiene_sus_logros(self):
        sonic = temas.TEMAS["sonic"]
        de_sonic = {logro.clave for logro in logros.catalogo(sonic)}
        de_minecraft = {logro.clave for logro in logros.catalogo(temas.MINECRAFT)}
        #en Sonic no se craftea, no hay granja ni gatito, y el Dragón del End es de Minecraft
        for clave in ("artesano", "maestro-herrero", "granjero", "amigo-de-bigotes", "matadragones"):
            self.assertNotIn(clave, de_sonic)
            self.assertIn(clave, de_minecraft)
        #pero sí hay colección y jefes
        self.assertIn("coleccion-completa", de_sonic)
        self.assertIn("cazajefes", de_sonic)
        #completar la colección es completar la de su tema
        from bot.funciones.coleccion import coleccion
        completa = logros.buscar("coleccion-completa")
        self.assertEqual(completa.meta_en(sonic), coleccion.total("sonic"))
        self.assertEqual(completa.meta_en(temas.MINECRAFT), coleccion.total("minecraft"))
        self.assertNotIn("coleccion-completa", {logro.clave for logro in logros.catalogo(temas.TEMAS["generico"])})

    def test_el_escaner_encuentra_minecraft(self):
        #con el tema de Minecraft sí tiene que encontrarlo (si no, la prueba no mira nada)
        self.assertTrue(restos_de_minecraft(temas.MINECRAFT))
        self.assertTrue(ayuda)
