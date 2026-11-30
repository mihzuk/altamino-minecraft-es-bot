"""Copias de seguridad diarias de la base de datos.

Se hace una copia al día en datos/copias/ y se guardan las últimas COPIAS_GUARDADAS. La copia
usa la copia en caliente de SQLite, así que es segura aunque el bot esté escribiendo.
"""

import logging
import os

log = logging.getLogger("bot")

#cuántas copias diarias se guardan (una semana)
COPIAS_GUARDADAS = 7
PREFIJO = "bot-"
EXTENSION = ".db"


def carpeta_de_copias(ruta_db: str) -> str:
    """Las copias van en una carpeta "copias" junto a la base de datos."""
    return os.path.join(os.path.dirname(os.path.abspath(ruta_db)), "copias")


def _copias(carpeta: str) -> list[str]:
    if not os.path.isdir(carpeta):
        return []
    return sorted(n for n in os.listdir(carpeta) if n.startswith(PREFIJO) and n.endswith(EXTENSION))


def copia_de_hoy(db, carpeta: str, dia: str, guardar: int = COPIAS_GUARDADAS) -> str | None:
    """Hace la copia del día si aún no existe y borra las más viejas.

    dia es la fecha en formato 2026-11-29. Devuelve la ruta de la copia nueva, o None si ya
    estaba hecha.
    """
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, f"{PREFIJO}{dia}{EXTENSION}")
    if os.path.exists(ruta):
        return None
    #primero a un archivo temporal: si algo falla a mitad, no queda una copia rota con buen nombre
    temporal = ruta + ".tmp"
    db.copiar_a(temporal)
    os.replace(temporal, ruta)
    for vieja in _copias(carpeta)[:-guardar]:
        try:
            os.remove(os.path.join(carpeta, vieja))
        except OSError as error:
            log.warning("No pude borrar la copia vieja %s: %s", vieja, error)
    return ruta
