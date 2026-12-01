import json
import tomllib
import unittest
from pathlib import Path

from bot.version import VERSION

RAIZ = Path(__file__).resolve().parents[1]


class PruebasVersion(unittest.TestCase):
    def test_lee_la_de_pyproject(self):
        with (RAIZ / "pyproject.toml").open("rb") as archivo:
            self.assertEqual(VERSION, tomllib.load(archivo)["project"]["version"])

    def test_coincide_con_la_de_release_please(self):
        #si no coinciden, release-please calcularía la siguiente desde otro número
        manifiesto = json.loads((RAIZ / ".release-please-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifiesto["."], VERSION)

    def test_sale_en_el_estado(self):
        from bot.funciones.staff import textos
        self.assertIn("{version}", textos.ESTADO)


if __name__ == "__main__":
    unittest.main()
