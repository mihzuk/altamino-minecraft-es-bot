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

    def test_el_commit_de_git(self):
        import tempfile

        from bot import version
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            self.assertIsNone(version.commit(raiz))
            git = raiz / ".git"
            (git / "refs" / "heads").mkdir(parents=True)
            (git / "HEAD").write_text("ref: refs/heads/production\n", encoding="utf-8")
            (git / "packed-refs").write_text("# pack-refs\n2b87e5462edadc0e7 refs/heads/production\n",
                                             encoding="utf-8")
            self.assertEqual(version.commit(raiz), "2b87e54")
            (git / "refs" / "heads" / "production").write_text("575b0821234\n", encoding="utf-8")
            self.assertEqual(version.commit(raiz), "575b082")
            #sin rama (detached)
            (git / "HEAD").write_text("abcdef0123456\n", encoding="utf-8")
            self.assertEqual(version.commit(raiz), "abcdef0")

    def test_sale_en_el_estado(self):
        from bot.funciones.staff import textos
        self.assertIn("{version}", textos.ESTADO)


if __name__ == "__main__":
    unittest.main()
