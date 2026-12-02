"""Pruebas: Ajustes, Config."""

import os
import tempfile
import unittest
import unittest.mock as mock

from bot import textos
from bot.nucleo import tiempo
from bot.nucleo.config import cargar_env
from tests.ayudantes import (
    nueva_db,
    responder,
    tearDownModule,  # noqa: F401
)


class TestAjustes(unittest.TestCase):
    def setUp(self):
        from bot.nucleo.ajustes import Ajustes
        from bot.nucleo.config import Config
        self.db = nueva_db()
        #un .env antiguo con las tarjetas apagadas
        self.config = Config(email="", password="", device_id=None, comunidad_id="", tarjetas=False)
        self.ajustes = Ajustes(self.db, self.config)

    def tearDown(self):
        tiempo.usar_zona("America/Bogota")

    def c(self, texto, staff=True):
        return responder(texto, db=self.db, es_staff=staff, ajustes=self.ajustes)

    def test_por_defecto_vale_el_env_y_si_no_el_de_siempre(self):
        self.assertFalse(self.ajustes.si("tarjetas"))
        self.assertTrue(self.ajustes.si("formato"))
        self.assertEqual(self.ajustes.numero("espera"), 3)
        self.assertEqual(self.ajustes.valor("normas"), "")
        from bot.nucleo.ajustes import Ajustes
        self.assertEqual(Ajustes(self.db).valor("tarjetas"), "si")

    def test_cambiar_y_quitar(self):
        self.assertEqual(self.c("!config tarjetas sí"), textos.config_ok("tarjetas", "si", True))
        self.assertIn("✅ sí", self.c("!config tarjetas sí"))
        self.assertTrue(self.ajustes.si("tarjetas"))
        #quitar vuelve a lo del .env
        self.c("!config tarjetas quitar")
        self.assertFalse(self.ajustes.si("tarjetas"))
        self.assertEqual(self.c("!config espera 5"), textos.config_ok("espera", "5", False))
        self.c("!config normas https://altamino.top/blog/normas")
        self.assertEqual(self.ajustes.valor("normas"), "https://altamino.top/blog/normas")

    def test_valores_malos(self):
        for texto in ["!config tarjetas quizas", "!config espera mucho", "!config espera 9999",
                      "!config normas no-es-enlace", "!config zona-horaria Marte/Base"]:
            self.assertTrue(self.c(texto).startswith("Ese valor no sirve"), texto)
        self.assertEqual(self.c("!config nada si"), textos.CONFIG_NO_EXISTE.format(clave="nada"))

    def test_la_zona_se_aplica_al_momento(self):
        self.c("!config zona-horaria Europe/Madrid")
        self.assertEqual(tiempo.ahora().tzinfo.key, "Europe/Madrid")

    def test_menu_y_submenus(self):
        from bot.nucleo.ajustes import AJUSTES, GRUPOS, OCULTOS, grupo_de
        #!config: solo los apartados, para que quepa en una pantalla
        menu = self.c("!config")
        for clave in GRUPOS:
            self.assertIn(f" {clave} ──", menu)
        self.assertNotIn("✅", menu)
        self.assertLessEqual(len(menu.splitlines()), 29)
        #cada submenú, con sus ajustes y nada más
        vistos = set()
        for clave, titulo in GRUPOS.items():
            sub = self.c(f"!config {clave}")
            self.assertLessEqual(len(sub.splitlines()), 29, clave)
            for ajuste in AJUSTES:
                if ajuste in OCULTOS:
                    continue
                if grupo_de(ajuste) == titulo:
                    self.assertIn(ajuste, sub)
                    vistos.add(ajuste)
        #todos los ajustes salen en algún submenú
        self.assertEqual(vistos, set(AJUSTES) - OCULTOS)
        #con tilde también, y los si/no con ✅ y ❌
        moderacion = self.c("!config moderación")
        self.assertIn("❌ automod", moderacion)
        self.assertIn("✅ formato", self.c("!config bigotes"))
        for oculto in ("ia-modelo", ".env", "BOT_"):
            self.assertNotIn(oculto, self.c("!config bigotes") + self.c("!config ia"))
        #!config ia con valor cambia el ajuste, no abre el submenú
        self.assertIn("✅ sí", self.c("!config ia si"))
        #uno solo: para qué sirve y cómo cambiarlo
        uno = self.c("!config despedida")
        self.assertIn("despedida: ❌ no", uno)
        self.assertIn("!config despedida si", uno)
        self.assertEqual(self.c("!config tarjetas si", staff=False), textos.SOLO_STAFF)


class TestConfig(unittest.TestCase):
    def test_quita_comillas(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, ".env")
            with open(ruta, "w", encoding="utf-8") as archivo:
                archivo.write('#comentario\nPRUEBA_A="con comillas"\nPRUEBA_B=sin comillas\n')
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("PRUEBA_A", None)
                os.environ.pop("PRUEBA_B", None)
                cargar_env(ruta)
                self.assertEqual(os.environ["PRUEBA_A"], "con comillas")
                self.assertEqual(os.environ["PRUEBA_B"], "sin comillas")


if __name__ == "__main__":
    unittest.main()
