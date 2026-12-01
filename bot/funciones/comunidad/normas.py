"""Las normas de la comunidad.

Por defecto son las de bot/datos/reglas.json. El staff las cambia desde el chat con !regla, y
entonces se guardan en la base de datos (así no hay que tocar el código ni el servidor).
"""

import json

from bot import datos

#clave de ajustes donde se guardan las normas cambiadas por el staff
CLAVE = "normas:lista"
MAX_NORMAS = 15
MAX_LARGO = 200


def lista(db) -> list[str]:
    guardado = db.ajuste(CLAVE)
    if guardado:
        try:
            return json.loads(guardado)
        except ValueError:
            pass
    return list(datos.cargar("reglas")["reglas"])


def _guardar(db, normas: list[str]) -> None:
    db.guardar_ajuste(CLAVE, json.dumps(normas, ensure_ascii=False))


def anadir(db, texto: str) -> bool:
    """Añade una norma al final. False si ya hay demasiadas o el texto no vale."""
    texto = " ".join(texto.split())
    normas = lista(db)
    if not texto or len(texto) > MAX_LARGO or len(normas) >= MAX_NORMAS:
        return False
    _guardar(db, [*normas, texto])
    return True


def quitar(db, numero: int) -> str | None:
    """Quita la norma número `numero` (empezando en 1). Devuelve su texto, o None si no existe."""
    normas = lista(db)
    if not 1 <= numero <= len(normas):
        return None
    quitada = normas.pop(numero - 1)
    _guardar(db, normas)
    return quitada


def restaurar(db) -> None:
    """Vuelve a las normas de bot/datos/reglas.json."""
    db.guardar_ajuste(CLAVE, None)
