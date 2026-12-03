"""Pruebas del flujo de blogs nuevos a partir del esquema de una presentación."""

import asyncio
import contextlib
import unittest
import unittest.mock as mock
from types import SimpleNamespace

from bot import comandos, textos
from bot.comandos.base import Respuesta, separar
from bot.dibujo import estilo
from bot.funciones.comunidad import presentaciones
from bot.funciones.utilidades import ia
from bot.nucleo import tiempo
from bot.nucleo.ajustes import Ajustes, enlace_publicacion
from tests.ayudantes import contexto, nueva_db, tearDownModule  # noqa: F401

TAG = "https://aminoapps.com/c/comunidad/tag/presentacion"
FOTO = "https://img.ejemplo/bigotes.jpg"


class PeticionesIA:
    def __init__(self, respuesta="TÍTULO: Bigotes\nCONTENIDO:\n[CU]¡Hola, comunidad!"):
        self.respuesta = respuesta
        self.recibidas = []

    async def __call__(self, url, cabeceras, cuerpo):
        self.recibidas.append((url, cabeceras, cuerpo))
        return 200, {"choices": [{"message": {"content": self.respuesta}}]}


class ClienteEnlaces:
    def __init__(self, com_id="123"):
        self.com_id = com_id
        self.enlaces = []

    async def get_from_link(self, enlace):
        self.enlaces.append(enlace)
        return SimpleNamespace(objectId="blog-origen", comId=self.com_id)


class TestPresentaciones(unittest.TestCase):
    def setUp(self):
        self.db = nueva_db()
        self.addCleanup(self.db.cerrar)
        self.ajustes = Ajustes(self.db)
        self.ajustes.poner("ia", "si")
        self.ajustes.poner("tag-presentacion", TAG)
        self.peticiones = PeticionesIA()
        self.cerebro = ia.IA("clave-de-prueba", "https://ia.ejemplo/chat", pedir=self.peticiones)
        self.cliente = ClienteEnlaces()
        self.ctx = contexto(
            self.db,
            autor_id="staff-1",
            autor_nick="Staff",
            com_id="123",
            chat_id="chat-staff",
            es_staff=True,
            ajustes=self.ajustes,
            ia=self.cerebro,
            cliente=self.cliente,
            sub_client=object(),
            foto_bot=FOTO,
        )
        self.blog_origen = {
            "blogId": "blog-origen",
            "ndcId": "123",
            "title": "Presentación de Mika",
            "content": "[CU]Sobre mí\nNombre: Mika\nAfición: construir casas",
            "mediaList": [{"url": "https://img.ejemplo/privada.jpg"}],
        }

    def pedir(self, texto):
        respuesta = comandos.responder(texto, self.ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    @contextlib.contextmanager
    def amino(self, publicar=None, subir=None):
        """AltAmino de mentira: lee el blog de origen, no descarga fotos y sube las imágenes."""
        async def leer_blog(_sub_client, _com_id, blog_id):
            self.assertEqual(blog_id, "blog-origen")
            return self.blog_origen

        async def descargar_foto(_url):
            return None

        publicar = publicar or mock.AsyncMock(return_value="blog-nuevo")
        subir = subir or mock.AsyncMock(side_effect=[f"https://img/{n}.jpg" for n in range(1, 4)])
        ruta = "bot.funciones.comunidad.comandos"
        with mock.patch(f"{ruta}.api.leer_blog", new=leer_blog), \
                mock.patch(f"{ruta}.fotos.descargar_foto", new=descargar_foto), \
                mock.patch(f"{ruta}.api.publicar_blog_con_imagenes", new=publicar), \
                mock.patch(f"{ruta}.api.subir_imagen", new=subir):
            yield publicar

    def test_el_esquema_omite_respuestas_y_conserva_campos(self):
        esquema = presentaciones.esquema_publicacion(self.blog_origen["content"])

        self.assertEqual(esquema.splitlines(), ["[CU]Sobre mí", "Nombre:", "Afición:"])
        self.assertNotIn("Mika", esquema)
        self.assertNotIn("casas", esquema)

    def test_el_esquema_conserva_las_preguntas_del_tag_sin_sus_respuestas(self):
        tag = ("[C]¿Cómo te llamas?\n[C]Mika\n¿Edad? 15\n[C]¿Cuál es tu bioma favorito?\n"
               "[C]Me encanta la jungla porque de pequeña jugaba allí con mi primo\n• construir")
        esquema = presentaciones.esquema_publicacion(tag)

        self.assertEqual(esquema.splitlines(), [
            "[C]¿Cómo te llamas?",
            #un texto corto centrado se queda como título: puede ser una respuesta corta
            "[C]Mika",
            "¿Edad?",
            "[C]¿Cuál es tu bioma favorito?",
            "[C][párrafo]",
            "• [elemento omitido]",
        ])

    def test_la_ia_puede_escribir_un_blog_largo(self):
        largo = "[C]¿Cómo te llamas?\nBigotes. " + "Miau. " * 300
        self.assertIsNotNone(presentaciones.analizar_respuesta(f"TÍTULO: Hola\nCONTENIDO:\n{largo}"))

    def test_preparar_solo_muestra_preview_y_publicar_crea_blog_nuevo(self):
        with self.amino() as publicar:
            respuesta = self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen")

            self.assertIsInstance(respuesta, Respuesta)
            #la maqueta de las imágenes va en el mismo mensaje (un JPEG)
            self.assertTrue(respuesta.imagen.startswith(b"\xff\xd8"))
            self.assertIn("Vista previa", respuesta.texto)
            self.assertIn("Bigotes", respuesta.texto)
            self.assertIn("publicar", respuesta.texto)
            publicar.assert_not_called()
            mensajes = self.peticiones.recibidas[0][2]["messages"]
            self.assertEqual([mensaje["role"] for mensaje in mensajes], ["system", "user"])
            self.assertIn("Nombre:", mensajes[-1]["content"])
            #el blog entero, no una respuesta de chat
            self.assertEqual(self.peticiones.recibidas[0][2]["max_completion_tokens"],
                             presentaciones.MAXIMO_TOKENS_IA)
            self.assertNotIn("Mika", mensajes[-1]["content"])
            self.assertNotIn("img.ejemplo", mensajes[-1]["content"])

            publicado = self.pedir("!presentacion publicar")

        self.assertIn("blog nuevo", publicado)
        #las imágenes en el orden de Amino: 1 la foto de Bigotes, 2 y 3 blancas
        publicar.assert_awaited_once_with(
            self.ctx.sub_client, "123", "Bigotes", presentaciones.vestir_blog("[CU]¡Hola, comunidad!"),
            [FOTO, "https://img/1.jpg", "https://img/2.jpg"],
        )
        self.assertIsNone(self.db.ajuste("presentacion-publicacion:123"))
        self.assertEqual(presentaciones.publicada(self.db, "123"), "blog-nuevo")

    def test_se_presenta_una_sola_vez_por_comunidad(self):
        with self.amino() as publicar:
            self.pedir("!presentacion preparar")
            self.pedir("!presentacion publicar")
            ya_hecha = textos.PRESENTACION_YA_HECHA.format(enlace="[Ver blog|ndc://x123/blog/blog-nuevo]")
            self.assertEqual(self.pedir("!presentacion preparar"), ya_hecha)
            self.assertEqual(self.pedir("!presentacion publicar"), ya_hecha)

        publicar.assert_awaited_once()
        #a la IA solo se le pidió la primera
        self.assertEqual(len(self.peticiones.recibidas), 1)

    def test_pocas_vistas_previas_al_dia_para_no_gastar_la_ia(self):
        with self.amino():
            for _ in range(presentaciones.PREPARACIONES_AL_DIA):
                self.assertIsInstance(self.pedir("!presentacion preparar"), Respuesta)
                self.pedir("!presentacion cancelar")
            self.assertEqual(self.pedir("!presentacion preparar"),
                             textos.PRESENTACION_LIMITE.format(limite=presentaciones.PREPARACIONES_AL_DIA))

        self.assertEqual(len(self.peticiones.recibidas), presentaciones.PREPARACIONES_AL_DIA)
        #al día siguiente se puede otra vez
        manana = tiempo.hoy().toordinal() + 1
        self.assertEqual(presentaciones.preparaciones_hoy(
            self.db, "123", type(tiempo.hoy()).fromordinal(manana).isoformat()), 0)

    def test_basta_con_el_codigo_del_enlace(self):
        with self.amino():
            self.assertIsInstance(self.pedir("!presentacion preparar NqKtYLXx"), Respuesta)

        self.assertEqual(self.cliente.enlaces, ["https://altamino.top/p/NqKtYLXx"])
        self.assertEqual(self.pedir("!presentacion preparar no<vale>"), textos.PRESENTACION_FORMATO)
        #y en !config tag-presentacion
        self.assertEqual(enlace_publicacion(" NqKtYLXx "), "https://altamino.top/p/NqKtYLXx")
        self.assertEqual(enlace_publicacion(TAG), TAG)
        self.assertIsNone(enlace_publicacion("dos palabras"))

    def test_preparar_sin_enlace_lee_el_tag_de_presentacion(self):
        with self.amino():
            respuesta = self.pedir("!presentación preparar")

        self.assertIsInstance(respuesta, Respuesta)
        self.assertEqual(self.cliente.enlaces, [TAG])

    def test_la_vista_previa_manda_el_texto_aparte_de_la_imagen(self):
        enviados = []

        async def enviar_a(chat_id, texto, menciones=None):
            enviados.append((chat_id, texto))

        self.ctx.enviar_a = enviar_a
        with self.amino():
            respuesta = self.pedir("!presentacion preparar")

        #el texto entero, en su propio mensaje; con la imagen, solo un pie corto
        self.assertEqual(len(enviados), 1)
        self.assertEqual(enviados[0][0], "chat-staff")
        self.assertIn("Vista previa", enviados[0][1])
        #el título del blog, ya con la estética de Amino
        self.assertIn("୨ ¡ʜᴏʟᴀ, ᴄᴏᴍᴜɴɪᴅᴀᴅ! ୧", enviados[0][1])
        self.assertEqual(respuesta.texto, textos.PRESENTACION_PIE_IMAGEN)
        self.assertIsNotNone(respuesta.imagen)

    def test_sin_tag_ni_enlace_explica_que_falta(self):
        self.ajustes.quitar("tag-presentacion")
        self.assertEqual(self.pedir("!presentacion preparar"), textos.PRESENTACION_SIN_TAG)
        self.assertEqual(self.cliente.enlaces, [])

    def test_sin_foto_de_perfil_la_portada_es_el_gatito_dibujado(self):
        self.ctx.foto_bot = None
        with self.amino() as publicar:
            self.pedir("!presentacion preparar")
            self.pedir("!presentacion publicar")

        self.assertEqual(publicar.await_args.args[4], [f"https://img/{n}.jpg" for n in range(1, 4)])

    def test_si_altamino_no_da_el_enlace_de_una_imagen_no_publica(self):
        with self.amino(subir=mock.AsyncMock(side_effect=["https://img/1.jpg", None])) as publicar:
            self.pedir("!presentacion preparar")
            self.assertEqual(self.pedir("!presentacion publicar"), textos.PRESENTACION_IMAGENES_ERROR)

        publicar.assert_not_called()

    def test_si_fallan_las_imagenes_no_publica_nada(self):
        with self.amino(subir=mock.AsyncMock(side_effect=OSError("caído"))) as publicar:
            self.pedir("!presentacion preparar")
            self.assertEqual(self.pedir("!presentacion publicar"), textos.PRESENTACION_IMAGENES_ERROR)

        publicar.assert_not_called()
        #sigue pendiente: se puede volver a intentar
        self.assertEqual(presentaciones.cargar(self.db, "123").estado, "pendiente")

    def test_la_ia_no_puede_poner_imagenes(self):
        self.assertEqual(presentaciones.analizar_respuesta("TÍTULO: Hola\nCONTENIDO:\n[IMG=otra] texto"),
                         ("Hola", "texto"))

    def test_perdona_los_detalles_del_formato(self):
        analizar = presentaciones.analizar_respuesta
        #Markdown, texto antes del título y el blog en la misma línea que CONTENIDO
        self.assertEqual(analizar("Aquí va:\n**TÍTULO:** Hola\n**CONTENIDO:** [C]¡Miau!\n```"),
                         ("Hola", "[C]¡Miau!"))
        #un título largo se acorta por una palabra, sin pasar del máximo
        titulo, _ = analizar("TÍTULO: " + "palabra " * 20 + "\nCONTENIDO:\ntexto")
        self.assertLessEqual(len(titulo), presentaciones.MAXIMO_TITULO)
        self.assertTrue(titulo.endswith("palabra"))
        #un blog larguísimo se corta por una línea
        _, contenido = analizar("TÍTULO: Hola\nCONTENIDO:\n" + "línea\n" * 2000)
        self.assertLessEqual(len(contenido), presentaciones.MAXIMO_CONTENIDO)
        self.assertTrue(contenido.endswith("línea"))
        #sin TÍTULO ni CONTENIDO (le pasa a menudo a la IA): el blog entero, con el título de siempre
        self.assertEqual(analizar("[C]¿Cómo te llamas?: Bigotes"),
                         (presentaciones.TITULO_POR_DEFECTO, "[C]¿Cómo te llamas?: Bigotes"))
        self.assertEqual(analizar("CONTENIDO:\n[C]¡Miau!"), (presentaciones.TITULO_POR_DEFECTO, "[C]¡Miau!"))
        #vacío, nada
        self.assertIsNone(analizar("   "))

    def test_viste_el_blog_con_la_estetica_de_bigotes_y_los_hashtags(self):
        blog = ("[CB]✦ Tag de presentación ✦\n[C]¿Cómo te llamas?: Bigotes, el gato\n"
                "[C]¿De dónde eres?\nDel tejado de AltAmino\n[CU]Sobre Minecraft\n"
                "Bioma favorito: el bosque de abedules\nUn párrafo cualquiera\n#Gatos\n"
                "[C]¿Cuántos años tienes?\n[C][párrafo] Tres, en años gatunos")
        vestido = presentaciones.vestir_blog(blog, ["#PresentaciónMC"])
        lineas = vestido.splitlines()

        #como sus mensajes: su encabezado, títulos ୨ ... ୧ con la barra, ◆ y su cierre
        self.assertEqual(lineas[:3], ["[CB]୨ ʙɪɢᴏᴛᴇꜱ ୧", "[CI]mi presentación", "[C]· · · ▰▰▰▰ · · ·"])
        self.assertIn("[CB]୨ ᴛᴀɢ ᴅᴇ ᴘʀᴇꜱᴇɴᴛᴀᴄɪᴏɴ ୧", lineas)
        self.assertIn("[CB]◆ ¿ᴄᴏᴍᴏ ᴛᴇ ʟʟᴀᴍᴀꜱ?", lineas)
        self.assertIn("[C]Bigotes, el gato", lineas)
        #la respuesta de la línea siguiente, debajo de su pregunta
        pregunta = lineas.index("[CB]◆ ¿ᴅᴇ ᴅᴏɴᴅᴇ ᴇʀᴇꜱ?")
        self.assertEqual(lineas[pregunta + 1], "[C]Del tejado de AltAmino")
        self.assertIn("[CB]୨ ꜱᴏʙʀᴇ ᴍɪɴᴇᴄʀᴀꜰᴛ ୧", lineas)
        self.assertIn("[C]◆ ʙɪᴏᴍᴀ ꜰᴀᴠᴏʀɪᴛᴏ: el bosque de abedules", lineas)
        self.assertIn("[C]Un párrafo cualquiera", lineas)
        #la ñ se queda y los marcadores de la plantilla que copie la IA, fuera
        self.assertIn("[CB]◆ ¿ᴄᴜᴀɴᴛᴏꜱ ᴀñᴏꜱ ᴛɪᴇɴᴇꜱ?", lineas)
        self.assertIn("[C]Tres, en años gatunos", lineas)
        self.assertIn("[CI]ᓚᘏᗢ ¡miau!", lineas)
        self.assertNotIn("[párrafo]", vestido)
        #los hashtags del tag y los de la IA, juntos al final
        self.assertEqual(lineas[-1], "[C]#PresentaciónMC #Gatos")
        self.assertEqual(vestido.count("#Gatos"), 1)

    def test_separador_solo_entre_parrafo_y_parrafo(self):
        blog = ("[C]Primer párrafo\n[C]que sigue aquí\n\n[C]Segundo párrafo\n\n[CU]Mis gustos\n\n"
                "[C]Tercer párrafo\n\nComida: pescado\n\nBebida: leche\n\n[C]Último")
        lineas = presentaciones.vestir_blog(blog, separador="[C]~ ✿ ~").splitlines()

        primero = lineas.index("[C]que sigue aquí")
        self.assertEqual(lineas[primero + 1:primero + 4], ["", "[C]~ ✿ ~", ""])
        #ni antes de un título (ya lleva su barra) ni entre campos
        self.assertEqual(lineas.count("[C]~ ✿ ~"), 1)
        #el de siempre, si el tema no pone otro
        self.assertIn(estilo.SEPARADOR_PARRAFO, presentaciones.vestir_blog("[C]Uno\n\n[C]Dos"))

    def test_no_publica_lo_que_ya_tiene_publicado(self):
        self.ctx.bot_id = "uid-bot"
        mios = mock.AsyncMock(return_value=[
            {"blogId": "viejo", "title": "Bigotes", "content": "", "author": {"uid": "uid-bot"}}])
        with self.amino() as publicar, mock.patch("bot.funciones.publicaciones.comandos.api.blogs_de", new=mios):
            self.pedir("!presentacion preparar")
            respuesta = self.pedir("!presentacion publicar")
        self.assertEqual(respuesta, textos.PUBLICACION_REPETIDA.format(
            titulo="Bigotes", enlace="[Ver blog|ndc://x123/blog/viejo]"))
        publicar.assert_not_called()
        #el borrador se queda, por si el staff borra el viejo y quiere publicar este
        self.assertIsNotNone(presentaciones.cargar(self.db, "123"))

    def test_el_esquema_conserva_los_hashtags(self):
        esquema = presentaciones.esquema_publicacion("Recuerda usar el hashtag #PresentaciónMC al final\n#Tag #123")
        self.assertEqual(esquema.splitlines(), ["[párrafo] #PresentaciónMC", "[párrafo] #Tag"])

    def test_los_comandos_se_reconocen_con_tildes(self):
        self.assertEqual(separar("!Presentación ver"), ("presentacion", ["ver"]))
        self.assertEqual(separar("!año"), ("año", []))

    def test_no_publica_sin_aprobacion_y_rechaza_otras_comunidades(self):
        with self.amino() as publicar:
            self.assertEqual(self.pedir("!presentacion publicar"), textos.PRESENTACION_SIN_BORRADOR)
            self.assertEqual(self.cliente.enlaces, [])

            self.cliente.com_id = "999"
            self.assertEqual(
                self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen"),
                textos.PRESENTACION_OTRA_COMUNIDAD,
            )
            publicar.assert_not_called()

    def test_requiere_staff_y_guarda_un_borrador_antes_de_publicar(self):
        self.ctx.es_staff = False
        self.assertEqual(
            self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen"),
            textos.SOLO_STAFF,
        )
        self.assertEqual(self.cliente.enlaces, [])

    def test_no_reintenta_una_publicacion_de_resultado_incierto(self):
        publicar = mock.AsyncMock(side_effect=TimeoutError("sin respuesta del servidor"))
        with self.amino(publicar=publicar):
            self.pedir("!presentacion preparar https://aminoapps.com/p/blog-origen")
            self.assertEqual(self.pedir("!presentacion publicar"), textos.PRESENTACION_RESULTADO_INCIERTO)
            self.assertEqual(self.pedir("!presentacion publicar"), textos.PRESENTACION_RESULTADO_INCIERTO)
            self.assertEqual(publicar.await_count, 1)
            self.assertEqual(
                self.pedir("!presentacion cancelar"),
                textos.PRESENTACION_CANCELAR_CONFIRMAR,
            )
            self.assertEqual(self.pedir("!presentacion cancelar confirmar"), textos.PRESENTACION_CANCELADA)


if __name__ == "__main__":
    unittest.main()
