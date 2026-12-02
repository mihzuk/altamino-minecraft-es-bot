"""Las normas de la comunidad.

Por defecto son las del tema de la comunidad (reglas.json de bot/datos/temas/<tema>). El staff las cambia desde el chat con !regla, y
entonces se guardan en la base de datos (así no hay que tocar el código ni el servidor). Cada
comunidad tiene las suyas.
"""

import json

from bot import datos

#clave de ajustes donde se guardan las normas cambiadas por el staff: normas:lista:302. Sin la
#comunidad al final, las de antes de haber varias (pasar_a_comunidad las mueve a la primera)
CLAVE = "normas:lista"
MAX_NORMAS = 15
MAX_LARGO = 200


def _clave(com_id) -> str:
    return f"{CLAVE}:{com_id}"


def lista(db, com_id, carpeta: str | None = None) -> list[str]:
    """Las normas de la comunidad: las que puso el staff o, si no, las de su tema."""
    guardado = db.ajuste(_clave(com_id))
    if guardado:
        try:
            return json.loads(guardado)
        except ValueError:
            pass
    return list(datos.cargar("reglas", carpeta)["reglas"])


def _guardar(db, com_id, normas: list[str]) -> None:
    db.guardar_ajuste(_clave(com_id), json.dumps(normas, ensure_ascii=False))


def anadir(db, com_id, texto: str, carpeta: str | None = None) -> bool:
    """Añade una norma al final. False si ya hay demasiadas o el texto no vale."""
    texto = " ".join(texto.split())
    normas = lista(db, com_id, carpeta)
    if not texto or len(texto) > MAX_LARGO or len(normas) >= MAX_NORMAS:
        return False
    _guardar(db, com_id, [*normas, texto])
    return True


def quitar(db, com_id, numero: int, carpeta: str | None = None) -> str | None:
    """Quita la norma número `numero` (empezando en 1). Devuelve su texto, o None si no existe."""
    normas = lista(db, com_id, carpeta)
    if not 1 <= numero <= len(normas):
        return None
    quitada = normas.pop(numero - 1)
    _guardar(db, com_id, normas)
    return quitada


def restaurar(db, com_id) -> None:
    """Vuelve a las normas del tema de la comunidad."""
    db.guardar_ajuste(_clave(com_id), None)


def pasar_a_comunidad(db, com_id) -> bool:
    """Las normas de antes de haber varias comunidades pasan a ser de esta. True si había."""
    antiguas = db.ajuste(CLAVE)
    if antiguas is None:
        return False
    if db.ajuste(_clave(com_id)) is None:
        db.guardar_ajuste(_clave(com_id), antiguas)
    db.guardar_ajuste(CLAVE, None)
    return True
