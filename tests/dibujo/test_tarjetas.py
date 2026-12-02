"""Pruebas: Tarjetas, Fotos."""

import asyncio
import unittest
import unittest.mock as mock
from types import SimpleNamespace

from PIL import Image

from bot import comandos
from bot.dibujo import coleccion, iconos, jefes, tarjetas, visuales
from tests.ayudantes import (
    abrir,
    foto_de_prueba,
    nueva_db,
    sin_fotos,
    tearDownModule,  # noqa: F401
    top,
)


class TestTarjetas(unittest.TestCase):
    def test_tarjeta_de_perfil(self):
        datos = tarjetas.DatosPerfil("Alex", foto_de_prueba(), 12, [("reputación", "4.380"),
                                     ("mensajes", "57"), ("trivia", "3")], "Le conozco desde el 29/11/2026")
        imagen = abrir(tarjetas.tarjeta_perfil(datos, logo=foto_de_prueba()))
        self.assertEqual((imagen.format, imagen.size), ("JPEG", (800, 496)))

    def test_fotos_que_faltan_rotas_o_animadas(self):
        for foto in (None, b"esto no es una imagen", foto_de_prueba("GIF", fotogramas=3)):
            datos = tarjetas.DatosPerfil("Alex", foto, None, [], None)
            self.assertEqual(abrir(tarjetas.tarjeta_perfil(datos, logo=foto)).size, (800, 496))

    def test_tarjeta_del_ranking_crece_con_las_filas(self):
        filas = [tarjetas.FilaTop(f"Jugador{i}", str(10 - i), "rep") for i in range(3)]
        tres = abrir(tarjetas.tarjeta_top("Top", "Reputación", filas))
        diez = abrir(tarjetas.tarjeta_top("Top", "Reputación", filas * 3 + filas[:1]))
        self.assertEqual(tres.width, 800)
        self.assertGreater(diez.height, tres.height)

    def test_tarjeta_con_fondo_de_perfil(self):
        con = tarjetas.DatosPerfil("Alex", None, 3, [("reputación", "1")], "x", fondo=foto_de_prueba())
        sin = tarjetas.DatosPerfil("Alex", None, 3, [("reputación", "1")], "x")
        imagen_con, imagen_sin = abrir(tarjetas.tarjeta_perfil(con)), abrir(tarjetas.tarjeta_perfil(sin))
        self.assertEqual(imagen_con.size, (800, 496))
        #arriba a la izquierda: con fondo no es el cielo azul
        self.assertNotEqual(imagen_con.getpixel((5, 5)), imagen_sin.getpixel((5, 5)))
        #un fondo roto no rompe la tarjeta: sale el cielo
        roto = tarjetas.DatosPerfil("Alex", None, 3, [], "x", fondo=b"basura")
        self.assertEqual(abrir(tarjetas.tarjeta_perfil(roto)).getpixel((5, 5)), imagen_sin.getpixel((5, 5)))

    def test_de_donde_sale_el_fondo(self):
        con_fondo = SimpleNamespace(extensions={"style": {"backgroundMediaList": [[100, "https://f/fondo.png"]]}},
                                    media_list=[[100, "https://f/galeria.png"]])
        solo_galeria = SimpleNamespace(extensions={"style": {"backgroundMediaList": None}},
                                       media_list=[[None], [100, "https://f/galeria.png", None]])
        nada = SimpleNamespace(extensions=None, media_list=None)
        self.assertEqual(comandos.fondo_de_perfil(con_fondo), "https://f/fondo.png")
        self.assertEqual(comandos.fondo_de_perfil(solo_galeria), "https://f/galeria.png")
        self.assertIsNone(comandos.fondo_de_perfil(nada))
        self.assertIsNone(comandos.fondo_de_perfil(None))

    def test_los_temas_de_comunidad_cambian_el_fondo_de_tarjetas(self):
        fondos = []
        for tema in ("minecraft", "sonic", "generico"):
            lienzo = Image.new("RGB", (1000, 320))
            visuales.dibujar_fondo(lienzo, tema, 240)
            fondos.append(lienzo)
        self.assertNotEqual(fondos[0].getpixel((0, 0)), fondos[1].getpixel((0, 0)))
        self.assertNotEqual(fondos[0].getpixel((0, 0)), fondos[2].getpixel((0, 0)))
        self.assertNotEqual(visuales.icono_dato("minecraft", "reputación"),
                            visuales.icono_dato("sonic", "reputación"))

    def test_todas_las_tarjetas_se_dibujan_en_los_tres_temas(self):
        for tema in ("minecraft", "sonic", "generico"):
            imagenes = (
                tarjetas.tarjeta_top("Top", "Reputación", [tarjetas.FilaTop("Alex", "12")], tema=tema),
                tarjetas.tarjeta_ship(tarjetas.DatosShip("Alex", "Sonic", 80, "Alexonic", "¡Buena pareja!",
                                                          tema=tema)),
                coleccion.tarjeta_mob(coleccion.DatosMob("Flicky", iconos.ANILLO, "comun", "Común",
                                                          "green_hill", "Un amigo veloz", "¡Nuevo!", tema=tema)),
                coleccion.tarjeta_album(coleccion.DatosAlbum(
                    "Alex", [coleccion.CasillaAlbum(iconos.ANILLO, "comun", 1)], tema=tema)),
                jefes.tarjeta_jefe(jefes.DatosJefe("Eggman", iconos.ANILLO, "green_hill", "¡Apareció!",
                                                    100, 100, pie="¡A luchar!", tema=tema)),
            )
        self.assertTrue(all(abrir(imagen).format == "JPEG" for imagen in imagenes), tema)

    def test_nombres_que_se_pueden_dibujar(self):
        casos = {"𝑀𝒶𝓇𝒾𝒾𝓂𝒾𝒶𝓊𝓋✨": "Mariimiauv", "León ‼️": "León !!", "  Steve  ": "Steve",
                 "🖤🖤": "aventurero", None: "aventurero", "Ñandú": "Ñandú"}
        for nombre, esperado in casos.items():
            self.assertEqual(tarjetas.nombre_dibujable(nombre), esperado, nombre)

    def test_perfil_responde_con_tarjeta(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-steve", "Steve")
        nativo = SimpleNamespace(level=7, reputation=12.4, nickname="Steve", icon="https://x/f.png")
        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos):
            respuesta = top("!perfil", db=db, perfil_nativo=nativo, tarjetas=True)
            #!perfil texto: la versión escrita aunque las tarjetas estén activadas
            texto = top("!perfil texto", db=db, perfil_nativo=nativo, tarjetas=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertEqual(abrir(respuesta.imagen).format, "JPEG")
        self.assertIn("ᴍᴇɴꜱᴀᴊᴇꜱ — 1", respuesta.respaldo)
        self.assertIsInstance(texto, str)

    def test_top_responde_con_tarjeta(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-steve", "Steve")
        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos):
            respuesta = top("!top mensajes", db=db, tarjetas=True)
        self.assertIsInstance(respuesta, comandos.Respuesta)
        self.assertEqual(abrir(respuesta.imagen).width, 800)
        self.assertIn("Steve — 1 mensajes", respuesta.respaldo)


class TestFotos(unittest.TestCase):
    def test_no_se_descarga_dos_veces_a_la_vez(self):
        from bot.amino import fotos
        llamadas = []

        async def descarga_lenta(url):
            llamadas.append(url)
            await asyncio.sleep(0.01)
            return b"foto"

        async def probar():
            fotos._memoria.clear()
            with mock.patch("bot.amino.fotos._descargar", descarga_lenta):
                #se empieza por adelantado y, mientras, la pide un comando
                fotos.precargar("https://ejemplo/a.png")
                resultado = await fotos.descargar_foto("https://ejemplo/a.png")
            return resultado

        self.assertEqual(asyncio.run(probar()), b"foto")
        self.assertEqual(llamadas, ["https://ejemplo/a.png"])

    def test_enlaces_que_no_valen(self):
        from bot.amino import fotos
        self.assertIsNone(asyncio.run(fotos.descargar_foto(None)))
        self.assertIsNone(asyncio.run(fotos.descargar_foto("ftp://raro")))


if __name__ == "__main__":
    unittest.main()
