"""Pruebas de la personalización del perfil: fondos, marcos, insignias, !armario y !vistazo."""

import asyncio
import io
import os
import sqlite3
import tempfile
import unittest
import unittest.mock as mock
from types import SimpleNamespace

from PIL import Image

from bot import comandos, textos
from bot.dibujo import escenas, iconos, marcos, tarjetas
from bot.funciones.comunidad import logros
from bot.funciones.economia import reglas_economia
from bot.funciones.economia.reglas_economia import TIENDA
from bot.funciones.perfil import apariencia
from bot.nucleo.db import BaseDeDatos
from bot.nucleo.db.migraciones import MIGRACIONES


async def sin_fotos(enlaces):
    return [None] * len(enlaces)


def abrir(jpeg: bytes) -> Image.Image:
    imagen = Image.open(io.BytesIO(jpeg))
    imagen.load()
    return imagen


def dar_logro(db, user_id: str, clave: str, cuando: int) -> None:
    db.ejecutar("INSERT INTO logros (com_id, user_id, clave, cuando) VALUES ('123', ?, ?, ?)",
                (user_id, clave, cuando))


class Base(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)
        self.db.registrar_mensaje("123", "uid-steve", "Steve")

    def c(self, texto, autor="uid-steve", **datos):
        ctx = comandos.Contexto(args=[], autor_id=autor, autor_nick="Steve", com_id="123", db=self.db, **datos)
        respuesta = comandos.responder(texto, ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def rico(self, esmeraldas=100_000):
        self.db.pagar_esmeraldas("123", "uid-steve", "Steve", esmeraldas)


class TestCatalogo(unittest.TestCase):
    def test_cada_fondo_y_marco_tiene_su_dibujo(self):
        fondos = {c.removeprefix("fondo_") for c, a in TIENDA.items() if a.tipo == "fondo"}
        self.assertEqual(fondos - {"llanura"}, set(escenas.ESCENAS) - escenas.NO_SE_VENDEN)
        marcos_tienda = {c.removeprefix("marco_") for c, a in TIENDA.items() if a.tipo == "marco"}
        self.assertEqual(marcos_tienda, set(marcos.MARCOS))
        for clave, articulo in TIENDA.items():
            self.assertTrue(clave.startswith(f"{articulo.tipo}_") or articulo.tipo in ("titulo", "mascota"), clave)
            if articulo.exclusivo:
                self.assertTrue(articulo.se_gana, clave)

    def test_cada_logro_tiene_icono(self):
        for logro in logros.catalogo():
            self.assertIn(logro.icono, iconos.POR_NOMBRE, logro.clave)

    def test_iconos_bien_dibujados(self):
        for nombre, (rejilla, colores) in iconos.POR_NOMBRE.items():
            self.assertTrue(all(len(fila) == len(rejilla[0]) for fila in rejilla), nombre)
            self.assertLessEqual(set("".join(rejilla)) - {"."}, set(colores), nombre)

    def test_buscar_por_tipo(self):
        buscar = reglas_economia.buscar
        self.assertEqual(buscar(TIENDA, "marco oro"), "marco_oro")
        self.assertEqual(buscar(TIENDA, "Marco de oro"), "marco_oro")
        self.assertEqual(buscar(TIENDA, "oro", "marco"), "marco_oro")
        self.assertEqual(buscar(TIENDA, "nether", "fondo"), "fondo_nether")
        self.assertEqual(buscar(TIENDA, "el end", "fondo"), "fondo_end")
        self.assertEqual(buscar(TIENDA, "océano"), "fondo_oceano")
        #con tipo, solo de ese tipo
        self.assertIsNone(buscar(TIENDA, "lobo", "fondo"))
        self.assertEqual(buscar(TIENDA, "lobo"), "lobo")

    def test_buscar_logros(self):
        self.assertEqual(logros.buscar("Cerebrito").clave, "cerebrito")
        self.assertEqual(logros.buscar("querido por todos").clave, "querido")
        self.assertEqual(logros.buscar("idolo de la comunidad").clave, "idolo")
        self.assertIsNone(logros.buscar("nada"))


class TestMigracion(unittest.TestCase):
    def test_el_titulo_y_la_mascota_pasan_a_equipado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "bot.db")
            #una base de datos como la de antes de la migración 21
            vieja = sqlite3.connect(ruta)
            for numero, sql in enumerate(MIGRACIONES[:20], start=1):
                vieja.executescript(sql)
                vieja.execute(f"PRAGMA user_version = {numero}")
            vieja.execute("INSERT INTO usuarios (com_id, user_id, nickname, primera_vez, ultimo_mensaje, "
                          "titulo, mascota) VALUES ('123', 'uid-1', 'Alex', 1, 1, 'leyenda', 'lobo')")
            vieja.commit()
            vieja.close()
            db = BaseDeDatos(ruta)
            try:
                puesto = apariencia.de(db, "123", "uid-1")
                self.assertEqual((puesto.titulo, puesto.mascota), ("leyenda", "lobo"))
                #las columnas viejas siguen ahí, pero el usuario se lee bien
                self.assertEqual(db.usuario("123", "uid-1").nickname, "Alex")
            finally:
                db.cerrar()


class TestFondosYMarcos(Base):
    def test_comprar_un_fondo_lo_pone(self):
        self.assertTrue(self.c("!comprar fondo nether").startswith("Nether cuesta"))
        self.rico()
        self.assertEqual(self.c("!comprar fondo nether"), textos.COMPRAR_FONDO.format(nombre="Nether"))
        self.assertEqual(apariencia.de(self.db, "123", "uid-steve").fondo, "fondo_nether")
        self.assertEqual(self.c("!comprar nether"), textos.COMPRAR_YA.format(nombre="Nether"))

    def test_la_llanura_es_gratis(self):
        self.assertEqual(self.c("!comprar fondo llanura"), textos.COMPRAR_YA.format(nombre="Llanura"))
        self.assertEqual(self.c("!fondo llanura"), textos.PUESTO.format(nombre="Llanura"))
        self.assertNotIn("Llanura", self.c("!tienda fondos"))

    def test_cambiar_y_quitar(self):
        self.assertEqual(self.c("!fondo nether"), textos.NO_LO_TIENES)
        self.rico()
        self.c("!comprar fondo nether")
        self.c("!comprar fondo end")
        lista = self.c("!fondo")
        self.assertIn("El End (puesto)", lista)
        self.assertIn("Nether", lista)
        self.assertEqual(self.c("!fondo nether"), textos.PUESTO.format(nombre="Nether"))
        self.assertEqual(self.c("!fondo quitar"), textos.QUITADOS["fondo"])
        self.assertIsNone(apariencia.de(self.db, "123", "uid-steve").fondo)

    def test_marcos(self):
        self.assertEqual(self.c("!marco"), textos.mis_cosas("marco", []))
        self.rico()
        self.assertEqual(self.c("!comprar marco de oro"), textos.COMPRAR_MARCO.format(nombre="Marco de oro"))
        self.assertEqual(self.c("!marco quitar"), textos.QUITADOS["marco"])
        self.assertEqual(self.c("!marco oro"), textos.PUESTO.format(nombre="Marco de oro"))
        self.assertEqual(apariencia.de(self.db, "123", "uid-steve").marco, "marco_oro")

    def test_tienda_por_secciones(self):
        general = self.c("!tienda")
        self.assertIn("Lobo (lobo)", general)
        self.assertNotIn("El End", general)
        self.assertIn("El End", self.c("!tienda fondos"))
        self.assertIn("Marco brillante", self.c("!tienda marcos"))
        #el tema de Minecraft le pone su nombre al enviarlo
        from bot.nucleo.temas import MINECRAFT
        self.assertIn("Marco de diamante", MINECRAFT.adaptar(self.c("!tienda marcos")))

    def test_exclusivo(self):
        self.assertEqual(self.c("!comprar arquitecto"),
                         textos.COMPRAR_EXCLUSIVO.format(nombre="Arquitecto de la semana", como=reglas_economia.RETO))

    def test_armario(self):
        self.rico()
        self.c("!comprar lobo")
        self.c("!comprar marco piedra")
        armario = self.c("!armario")
        self.assertIn("Lobo ✓", armario)
        self.assertIn("Marco de piedra ✓", armario)
        self.assertIn("Llanura", armario)


class TestInsignias(Base):
    def test_sin_insignias(self):
        self.assertEqual(self.c("!insignias"), textos.mis_insignias([], elegidas=False))

    def test_por_defecto_las_ultimas(self):
        for i, clave in enumerate(["charlatan", "cerebrito", "artesano", "constante"]):
            dar_logro(self.db, "uid-steve", clave, 100 + i)
        puesto = apariencia.de(self.db, "123", "uid-steve")
        visibles = apariencia.insignias_visibles(self.db, "123", "uid-steve", puesto)
        self.assertEqual([lg.clave for lg in visibles], ["constante", "artesano", "cerebrito"])

    def test_elegir_y_volver_a_las_automaticas(self):
        for i, clave in enumerate(["charlatan", "cerebrito", "querido", "constante"]):
            dar_logro(self.db, "uid-steve", clave, 100 + i)
        self.assertEqual(self.c("!insignias charlatan cerebrito"),
                         textos.INSIGNIAS_OK.format(nombres="Charlatán · Cerebrito"))
        #los nombres con espacios, separados por comas
        self.assertEqual(self.c("!insignias Querido por todos, charlatan"),
                         textos.INSIGNIAS_OK.format(nombres="Querido por todos · Charlatán"))
        puesto = apariencia.de(self.db, "123", "uid-steve")
        self.assertEqual(puesto.insignias, ("querido", "charlatan"))
        self.assertIn("Querido por todos (querido) ✓", self.c("!insignias"))
        #una que no tiene: no cambia nada
        self.assertEqual(self.c("!insignias magnate"), textos.INSIGNIAS_NO)
        self.assertEqual(apariencia.de(self.db, "123", "uid-steve").insignias, ("querido", "charlatan"))
        self.assertEqual(self.c("!insignias auto"), textos.INSIGNIAS_AUTO)
        self.assertEqual(apariencia.de(self.db, "123", "uid-steve").insignias, ())

    def test_salen_en_el_perfil_escrito(self):
        dar_logro(self.db, "uid-steve", "cerebrito", 100)
        self.assertIn("Cerebrito", self.c("!perfil"))


class TestTarjeta(Base):
    def datos(self, **extra):
        return tarjetas.DatosPerfil("Steve", None, 3, [("reputación", "1")], "x", **extra)

    def test_cada_fondo_y_marco_se_dibuja(self):
        llanura = abrir(tarjetas.tarjeta_perfil(self.datos()))
        for escena in escenas.ESCENAS:
            imagen = abrir(tarjetas.tarjeta_perfil(self.datos(escena=escena)))
            self.assertEqual(imagen.size, llanura.size)
            self.assertNotEqual(imagen.getpixel((5, 5)), llanura.getpixel((5, 5)), escena)
        for marco in marcos.MARCOS:
            imagen = abrir(tarjetas.tarjeta_perfil(self.datos(marco=marco)))
            #el borde del marco cae donde antes estaba el cielo
            self.assertNotEqual(imagen.getpixel((40, 120)), llanura.getpixel((40, 120)), marco)

    def test_la_llanura_tapa_el_fondo_de_altamino(self):
        foto = io.BytesIO()
        Image.new("RGB", (64, 64), (200, 30, 90)).save(foto, "PNG")
        con_fondo = abrir(tarjetas.tarjeta_perfil(self.datos(fondo=foto.getvalue())))
        llanura = abrir(tarjetas.tarjeta_perfil(self.datos(fondo=foto.getvalue(), escena="llanura")))
        cielo = abrir(tarjetas.tarjeta_perfil(self.datos()))
        self.assertNotEqual(con_fondo.getpixel((5, 5)), cielo.getpixel((5, 5)))
        self.assertEqual(llanura.getpixel((5, 5)), cielo.getpixel((5, 5)))

    def test_insignias_arriba_a_la_derecha(self):
        sin = abrir(tarjetas.tarjeta_perfil(self.datos()))
        con = abrir(tarjetas.tarjeta_perfil(self.datos(insignias=[iconos.PICO])))
        #la casilla de la insignia ocupa la esquina de arriba a la derecha (en la imagen reducida)
        self.assertNotEqual(con.getpixel((740, 30)), sin.getpixel((740, 30)))

    def test_perfil_con_lo_puesto(self):
        self.rico()
        self.c("!comprar fondo end")
        nativo = SimpleNamespace(level=7, reputation=12.4, nickname="Steve", icon=None)
        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos):
            respuesta = self.c("!perfil", perfil_nativo=nativo, tarjetas=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        #el cielo del End es casi negro
        self.assertLess(sum(abrir(respuesta.imagen).getpixel((5, 5))), 100)


class TestVistazo(Base):
    def setUp(self):
        super().setUp()
        self.nativo = SimpleNamespace(level=7, reputation=12.4, nickname="Steve", icon=None)

    def vistazo(self, texto, tarjetas_=True):
        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos):
            return self.c(texto, perfil_nativo=self.nativo, tarjetas=tarjetas_)

    def test_formato(self):
        self.assertEqual(self.vistazo("!vistazo"), textos.VISTAZO_FORMATO)
        self.assertEqual(self.vistazo("!vistazo lobo"), textos.VISTAZO_FORMATO)
        self.assertEqual(self.vistazo("!vistazo fondo nether", tarjetas_=False), textos.VISTAZO_SIN_TARJETAS)

    def test_ensena_el_precio_sin_comprarlo(self):
        respuesta = self.vistazo("!vistazo fondo nether")
        self.assertEqual(respuesta.texto, textos.VISTAZO_PRECIO.format(nombre="Nether", precio="3.000",
                                                                         clave="fondo_nether"))
        self.assertLess(sum(abrir(respuesta.imagen).getpixel((5, 5))), 250)
        #no se ha puesto ni comprado nada
        self.assertIsNone(apariencia.de(self.db, "123", "uid-steve").fondo)

    def test_si_ya_es_suyo(self):
        respuesta = self.vistazo("!vistazo marco piedra")
        self.assertIn("Marco de piedra", respuesta.texto)
        self.rico()
        self.c("!comprar marco piedra")
        respuesta = self.vistazo("!vistazo marco piedra")
        self.assertEqual(respuesta.texto, textos.VISTAZO_TUYO.format(nombre="Marco de piedra", tipo="marco"))


if __name__ == "__main__":
    unittest.main()
