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


def commit(raiz: Path | None = None) -> str | None:
    """El commit que está corriendo (los 7 primeros caracteres), leído de .git sin llamar a git.
    None si no hay .git (por ejemplo en la imagen Docker)."""
    git = (raiz or _PYPROJECT.parent) / ".git"
    try:
        cabeza = (git / "HEAD").read_text(encoding="utf-8").strip()
        if not cabeza.startswith("ref: "):
            return cabeza[:7] or None
        rama = cabeza.removeprefix("ref: ")
        suelta = git / rama
        if suelta.exists():
            return suelta.read_text(encoding="utf-8").strip()[:7] or None
        #las ramas empaquetadas (git gc) están todas en packed-refs
        for linea in (git / "packed-refs").read_text(encoding="utf-8").splitlines():
            if linea.endswith(" " + rama):
                return linea[:7]
    except OSError:
        return None
    return None


def visible() -> str:
    """«1.1.0 (2b87e54)»: la versión y el commit, para !estado."""
    hash_ = commit()
    return VERSION + (f" ({hash_})" if hash_ else "")


def descripcion() -> str:
    """«Bigotes 1.1.0 (2b87e54)»: para la consola al arrancar, y así se ve qué código corre."""
    return f"Bigotes {visible()}"
