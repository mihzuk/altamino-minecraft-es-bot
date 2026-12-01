"""La versión de Bigotes, leída de pyproject.toml.

El número lo pone release-please (GitHub Actions) al publicar cada versión: aquí solo se lee,
para !estado y para saber cuándo hay novedades que contar.
"""

import tomllib
from pathlib import Path

#pyproject.toml está en la raíz del proyecto, junto a main.py
_PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def _leer() -> str:
    try:
        with _PYPROJECT.open("rb") as archivo:
            return str(tomllib.load(archivo)["project"]["version"])
    except (OSError, KeyError, tomllib.TOMLDecodeError):
        return "desconocida"


VERSION = _leer()
