"""!tag: respuestas propias que crea el staff. Con !tag crear normas-server texto, cualquiera
puede escribir !normas-server y Bigotes contesta con ese texto."""

import re

MAX_TAGS = 50
MAX_TEXTO = 1000
#letras, números y guiones; empieza por letra
_NOMBRE = re.compile(r"^[a-z][a-z0-9-]{1,19}$")


def nombre_valido(nombre: str, comandos_existentes) -> bool:
    """Que tenga buen formato y no pise un comando del bot."""
    return bool(_NOMBRE.match(nombre)) and nombre not in comandos_existentes


def crear(db, com_id, nombre: str, texto: str, autor_id: str) -> bool:
    """Crea o cambia un tag. False si ya hay demasiados (y este es nuevo) o el texto no vale."""
    texto = texto.strip()
    if not texto or len(texto) > MAX_TEXTO:
        return False
    existe = obtener(db, com_id, nombre) is not None
    if not existe and len(lista(db, com_id)) >= MAX_TAGS:
        return False
    db.ejecutar("INSERT INTO tags (com_id, nombre, texto, autor_id, creado) VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT (com_id, nombre) DO UPDATE SET texto = excluded.texto, autor_id = excluded.autor_id",
                (str(com_id), nombre, texto, autor_id, db.ahora()))
    return True


def obtener(db, com_id, nombre: str) -> str | None:
    fila = db.fila("SELECT texto FROM tags WHERE com_id = ? AND nombre = ?", (str(com_id), nombre))
    return fila["texto"] if fila else None


def borrar(db, com_id, nombre: str) -> bool:
    return db.ejecutar("DELETE FROM tags WHERE com_id = ? AND nombre = ?", (str(com_id), nombre)).rowcount == 1


def lista(db, com_id) -> list[str]:
    return [f["nombre"] for f in db.filas("SELECT nombre FROM tags WHERE com_id = ? ORDER BY nombre", (str(com_id),))]
