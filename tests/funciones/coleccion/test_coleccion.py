"""Pruebas de la colección de mobs: catálogo, !explorar, liberar, intercambios y tarjetas."""

import asyncio
import io
import random
import unittest
from collections import Counter
from types import SimpleNamespace
import unittest.mock as mock

from PIL import Image

from bot import comandos, textos
from bot.dibujo import escenas
from bot.funciones.coleccion import coleccion
from bot.funciones.coleccion.coleccion import RAREZAS, Espera, Fallo, Hallazgo
from bot.funciones.comunidad import logros
from bot.funciones.perfil import apariencia
from bot.nucleo.db import BaseDeDatos

DIA = "2026-11-30"


async def sin_fotos(enlaces):
    return [None] * len(enlaces)


def abrir(jpeg: bytes) -> Image.Image:
    imagen = Image.open(io.BytesIO(jpeg))
    imagen.load()
    return imagen


class Base(unittest.TestCase):
    def setUp(self):
        self.ahora = [1_000_000]
        self.db = BaseDeDatos(reloj=lambda: self.ahora[0])
        self.addCleanup(self.db.cerrar)
        self.db.registrar_mensaje("123", "uid-steve", "Steve")
        self.db.registrar_mensaje("123", "uid-alex", "Alex")
        self.mobs = coleccion.de_tema()

    def c(self, texto, autor="uid-steve", nick="Steve", **datos):
        ctx = comandos.Contexto(args=[], autor_id=autor, autor_nick=nick, com_id="123", db=self.db, **datos)
        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos):
            respuesta = comandos.responder(texto, ctx)
            return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def dar(self, user_id, clave, cuantos=1, brillante=False):
        for _ in range(cuantos):
            coleccion.guardar(self.db, "123", user_id, self.mobs[clave], brillante)

    def esperar(self, segundos):
        self.ahora[0] += segundos


class TestCatalogo(unittest.TestCase):
    def test_bien_escrito(self):
        mobs = coleccion.de_tema()
        self.assertEqual(len(mobs), 40)
        for mob in mobs.values():
            self.assertIn(mob.rareza, RAREZAS, mob.clave)
            self.assertIn(mob.lugar, coleccion.LUGARES, mob.clave)
            self.assertTrue(mob.lugar == "llanura" or mob.lugar in escenas.ESCENAS, mob.clave)
            rejilla, colores = mob.icono
            self.assertEqual(len(rejilla), 8, mob.clave)
            self.assertTrue(all(len(fila) == 8 for fila in rejilla), mob.clave)
            self.assertLessEqual(set("".join(rejilla)) - {"."}, set(colores), mob.clave)
            self.assertTrue(mob.dato.endswith((".", "!")), mob.clave)
        for rareza in RAREZAS:
            self.assertTrue(any(m.rareza == rareza for m in mobs.values()), rareza)

    def test_probabilidades_y_precios(self):
        self.assertAlmostEqual(sum(r.probabilidad for r in RAREZAS.values()), 100)
        #liberar da de media menos de lo que cuesta explorar: la colección no crea esmeraldas
        media = sum(r.probabilidad / 100 * r.valor for r in RAREZAS.values())
        self.assertLess(media, coleccion.PRECIO_EXPLORAR)

    def test_el_logro_de_completarla_pide_todos(self):
        completa = next(lg for lg in logros.catalogo() if lg.clave == "coleccion-completa")
        self.assertEqual(completa.meta, coleccion.total())

    def test_buscar(self):
        self.assertEqual(coleccion.buscar("Gólem de hierro").clave, "golem_hierro")
        self.assertEqual(coleccion.buscar("golem de hierro").clave, "golem_hierro")
        self.assertEqual(coleccion.buscar("ARAÑA").clave, "arana")
        self.assertEqual(coleccion.buscar("zombis").clave, "zombi")
        self.assertIsNone(coleccion.buscar("dragón"))

    def test_tirar_sigue_las_rarezas(self):
        azar = random.Random(7)
        veces = Counter(coleccion.tirar(azar)[0].rareza for _ in range(20_000))
        self.assertAlmostEqual(veces["comun"] / 20_000, 0.60, delta=0.02)
        self.assertAlmostEqual(veces["legendario"] / 20_000, 0.005, delta=0.003)
        #con mínima épica, nunca sale nada peor
        for _ in range(200):
            self.assertIn(coleccion.tirar(azar, minima="epico")[0].rareza, ("epico", "legendario"))


class TestExplorar(Base):
    def explorar(self, pagar=False, azar=None):
        return coleccion.explorar(self.db, "123", "uid-steve", "Steve", DIA, pagar=pagar,
                                  azar=azar or random.Random(1))

    def test_gratis_y_luego_esperar(self):
        primero = self.explorar()
        self.assertIsInstance(primero, Hallazgo)
        self.assertTrue(primero.nuevo)
        self.assertEqual(primero.distintos, 1)
        espera = self.explorar()
        self.assertIsInstance(espera, Espera)
        self.assertEqual(espera.hasta, self.ahora[0] + coleccion.ESPERA_GRATIS)
        self.esperar(coleccion.ESPERA_GRATIS)
        self.assertIsInstance(self.explorar(), Hallazgo)

    def test_pagar(self):
        self.explorar()
        self.assertIs(self.explorar(pagar=True), Fallo.POBRE)
        self.db.pagar_esmeraldas("123", "uid-steve", "Steve", 10_000)
        for _ in range(coleccion.MAX_PAGADAS_AL_DIA):
            self.assertIsInstance(self.explorar(pagar=True), Hallazgo)
        self.assertIs(self.explorar(pagar=True), Fallo.TOPE)
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"),
                         10_000 - coleccion.MAX_PAGADAS_AL_DIA * coleccion.PRECIO_EXPLORAR)
        #pidiendo pagar cuando toca la gratis, no se cobra
        self.esperar(coleccion.ESPERA_GRATIS)
        antes = self.db.esmeraldas("123", "uid-steve")
        self.assertIsInstance(self.explorar(pagar=True), Hallazgo)
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), antes)

    def test_repetidos_y_brillantes(self):
        self.dar("uid-steve", "zombi")
        hallazgo = coleccion.guardar(self.db, "123", "uid-steve", self.mobs["zombi"], True)
        self.assertFalse(hallazgo.nuevo)
        self.assertEqual(hallazgo.copias, 2)
        entrada = coleccion.de(self.db, "123", "uid-steve")["zombi"]
        self.assertEqual((entrada.cantidad, entrada.brillantes), (1, 1))

    def test_completar_da_los_premios_una_vez(self):
        claves = list(self.mobs)
        for clave in claves[:-1]:
            self.dar("uid-steve", clave)
        self.assertFalse(apariencia.tiene(self.db, "123", "uid-steve", "coleccionista"))
        ultimo = coleccion.guardar(self.db, "123", "uid-steve", self.mobs[claves[-1]], False)
        self.assertTrue(ultimo.completada)
        self.assertTrue(apariencia.tiene(self.db, "123", "uid-steve", "coleccionista"))
        self.assertTrue(apariencia.tiene(self.db, "123", "uid-steve", "marco_coleccionista"))
        otra = coleccion.guardar(self.db, "123", "uid-steve", self.mobs[claves[-1]], False)
        self.assertFalse(otra.completada)
        self.assertIn("coleccion-completa", [lg.clave for lg in logros.revisar(self.db, "123", "uid-steve")])

    def test_logros(self):
        self.dar("uid-steve", "zombi", brillante=True)
        self.assertIn("brillo", [lg.clave for lg in logros.revisar(self.db, "123", "uid-steve")])


class TestComandos(Base):
    def test_explorar_texto_y_espera(self):
        with mock.patch("bot.funciones.coleccion.coleccion.tirar", lambda azar=None, **_: (self.mobs["creeper"], False)):
            texto = self.c("!explorar")
        self.assertIn("[CB]Creeper", texto)
        self.assertIn(textos.MOB_NUEVO, texto)
        self.assertIn("Colección 1/40", texto)
        self.assertIn("!explorar pagar", self.c("!explorar"))
        self.assertEqual(self.c("!explorar pagar"), textos.EXPLORAR_POBRE.format(precio=60, tienes="0"))

    def test_explorar_con_tarjeta(self):
        with mock.patch("bot.funciones.coleccion.coleccion.tirar", lambda azar=None, **_: (self.mobs["warden"], True)):
            respuesta = self.c("!explorar", tarjetas=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertEqual(abrir(respuesta.imagen).format, "JPEG")
        self.assertIn("Warden", respuesta.texto)
        self.assertIn("BRILLANTE", respuesta.texto)
        self.assertIn("[CB]Warden ✨", respuesta.respaldo)

    def test_coleccion(self):
        self.assertEqual(self.c("!coleccion"), textos.COLECCION_VACIA)
        self.dar("uid-steve", "zombi", 3)
        self.dar("uid-steve", "warden", brillante=True)
        texto = self.c("!coleccion")
        self.assertIn("2 de 40 mobs", texto)
        self.assertIn("Zombi x3", texto)
        self.assertIn("Warden ✨", texto)
        album = self.c("!coleccion", tarjetas=True)
        self.assertEqual(abrir(album.imagen).width, 800)
        #la de otro
        self.assertEqual(self.c("!coleccion @Alex", menciones=["uid-alex"]),
                         textos.COLECCION_VACIA_OTRO.format(nombre="Alex"))

    def test_mob(self):
        self.assertEqual(self.c("!mob"), textos.MOB_FORMATO)
        self.assertIn(textos.MOB_NO_TIENES, self.c("!mob warden"))
        self.dar("uid-steve", "warden")
        ficha = self.c("!mob Warden")
        self.assertIn(textos.MOB_TIENES.format(copias=1), ficha)
        self.assertIn("1000 esmeraldas", ficha)
        self.assertIsInstance(self.c("!mob warden", tarjetas=True), comandos.Respuesta)

    def test_liberar(self):
        self.assertEqual(self.c("!liberar"), textos.LIBERAR_FORMATO)
        self.dar("uid-steve", "zombi", 4)
        self.assertEqual(self.c("!liberar zombi 2"), textos.LIBERAR_OK.format(cuantos=2, mob="Zombi", esmeraldas="10",
                                                                              total="10"))
        self.assertEqual(self.c("!liberar zombi todos"),
                         textos.LIBERAR_OK.format(cuantos=1, mob="Zombi", esmeraldas="5", total="15"))
        #el último no se libera
        self.assertEqual(self.c("!liberar zombi"), textos.LIBERAR_NO.format(mob="Zombi"))
        self.assertEqual(coleccion.de(self.db, "123", "uid-steve")["zombi"].copias, 1)

    def test_liberar_con_brillante(self):
        self.dar("uid-steve", "zombi", 2)
        self.dar("uid-steve", "zombi", brillante=True)
        self.c("!liberar zombi todos")
        entrada = coleccion.de(self.db, "123", "uid-steve")["zombi"]
        self.assertEqual((entrada.cantidad, entrada.brillantes), (0, 1))

    def test_favorito_en_el_perfil(self):
        self.assertEqual(self.c("!favorito creeper"), textos.FAVORITO_NO_LO_TIENES.format(mob="Creeper"))
        self.dar("uid-steve", "creeper")
        self.assertEqual(self.c("!favorito creeper"), textos.FAVORITO_OK.format(mob="Creeper"))
        self.assertIn("Creeper", self.c("!perfil"))
        nativo = SimpleNamespace(level=3, reputation=1, nickname="Steve", icon=None)
        con = self.c("!perfil", perfil_nativo=nativo, tarjetas=True)
        self.c("!favorito quitar")
        sin = self.c("!perfil", perfil_nativo=nativo, tarjetas=True)
        self.assertNotEqual(con.imagen, sin.imagen)

    def test_top(self):
        self.dar("uid-steve", "zombi")
        self.dar("uid-alex", "zombi")
        self.dar("uid-alex", "creeper")
        texto = self.c("!top coleccion")
        self.assertLess(texto.index("Alex"), texto.index("Steve"))
        self.assertIn("2 mobs", texto)
        self.assertEqual(self.c("!top-coleccion"), texto)


class TestIntercambios(Base):
    def setUp(self):
        super().setUp()
        self.dar("uid-steve", "creeper")
        self.dar("uid-alex", "enderman")

    def proponer(self, texto="!intercambiar @Alex creeper por enderman"):
        return self.c(texto, menciones=["uid-alex"])

    def test_aceptar(self):
        respuesta = self.proponer()
        self.assertIn("su Creeper a cambio de su Enderman", respuesta.texto)
        self.assertEqual(respuesta.menciones, ["uid-alex"])
        hecho = self.c("!aceptar", autor="uid-alex", nick="Alex")
        self.assertIn("Trato hecho", hecho.texto)
        self.assertEqual(set(coleccion.de(self.db, "123", "uid-steve")), {"enderman"})
        self.assertEqual(set(coleccion.de(self.db, "123", "uid-alex")), {"creeper"})
        #ya no queda nada pendiente
        self.assertEqual(self.c("!aceptar", autor="uid-alex", nick="Alex"), textos.NADA_PENDIENTE)

    def test_rechazar_y_caducar(self):
        self.proponer()
        self.assertIn("no quiere el cambio", self.c("!rechazar", autor="uid-alex", nick="Alex").texto)
        self.proponer()
        self.esperar(coleccion.DURACION_INTERCAMBIO + 1)
        self.assertEqual(self.c("!aceptar", autor="uid-alex", nick="Alex"), textos.NADA_PENDIENTE)
        self.assertEqual(set(coleccion.de(self.db, "123", "uid-steve")), {"creeper"})

    def test_lo_que_falta(self):
        self.assertEqual(self.c("!intercambiar creeper por enderman"), textos.INTERCAMBIO_FORMATO)
        self.assertEqual(self.proponer("!intercambiar @Alex zombi por enderman"),
                         textos.INTERCAMBIO_NO_TIENES.format(mob="Zombi"))
        self.assertEqual(self.proponer("!intercambiar @Alex creeper por warden"),
                         textos.INTERCAMBIO_NO_TIENE.format(nombre="Alex", mob="Warden"))
        self.assertEqual(self.c("!intercambiar @Steve creeper por zombi", menciones=["uid-steve"]),
                         textos.INTERCAMBIO_CONTIGO)

    def test_si_mientras_tanto_ya_no_lo_tiene(self):
        self.proponer()
        self.db.ejecutar("UPDATE coleccion SET cantidad = 0 WHERE user_id = 'uid-steve'")
        self.assertEqual(self.c("!aceptar", autor="uid-alex", nick="Alex"), textos.INTERCAMBIO_YA_NO)

    def test_nombres_largos_y_nick_con_espacios(self):
        self.dar("uid-steve", "golem_hierro")
        self.dar("uid-alex", "guardian_anciano")
        respuesta = self.proponer("!intercambiar @Alex el Grande gólem de hierro por guardián anciano")
        self.assertIn("su Gólem de hierro a cambio de su Guardián anciano", respuesta.texto)

    def test_la_boda_va_antes(self):
        """Con una boda y un intercambio pendientes, !aceptar contesta primero a la boda."""
        from bot.funciones.roleplay.matrimonio import GestorPropuestas
        propuestas = GestorPropuestas()
        propuestas.proponer("123", "uid-steve", "Steve", "uid-alex", "Alex")
        self.proponer()
        boda = self.c("!aceptar", autor="uid-alex", nick="Alex", propuestas=propuestas)
        self.assertNotIn("Trato hecho", boda.texto)
        self.assertIn("Trato hecho", self.c("!aceptar", autor="uid-alex", nick="Alex", propuestas=propuestas).texto)


if __name__ == "__main__":
    unittest.main()
