"""!cita: guardar frases memorables de la comunidad (respondiendo al mensaje) y sacarlas al azar."""

from dataclasses import dataclass

MAX_TEXTO = 300


@dataclass(frozen=True)
class Cita:
    id: int
    user_id: str
    nickname: str | None
    texto: str


def guardar(db, com_id, user_id: str, nickname: str | None, texto: str, guardada_por: str) -> Cita | None:
    """None si el texto está vacío, es demasiado largo o ya estaba guardado."""
    texto = " ".join((texto or "").split())
    if not texto or len(texto) > MAX_TEXTO:
        return None
    if db.fila("SELECT 1 FROM citas WHERE com_id = ? AND texto = ?", (str(com_id), texto)):
        return None
    cursor = db.ejecutar("INSERT INTO citas (com_id, user_id, nickname, texto, guardada_por, creada) "
                         "VALUES (?, ?, ?, ?, ?, ?)", (str(com_id), user_id, nickname, texto, guardada_por, db.ahora()))
    return Cita(cursor.lastrowid, user_id, nickname, texto)


def al_azar(db, com_id, user_id: str | None = None) -> Cita | None:
    """Una cita al azar de la comunidad, o de una persona."""
    if user_id:
        fila = db.fila("SELECT * FROM citas WHERE com_id = ? AND user_id = ? ORDER BY RANDOM() LIMIT 1",
                       (str(com_id), user_id))
    else:
        fila = db.fila("SELECT * FROM citas WHERE com_id = ? ORDER BY RANDOM() LIMIT 1", (str(com_id),))
    return Cita(fila["id"], fila["user_id"], fila["nickname"], fila["texto"]) if fila else None


def borrar(db, com_id, cita_id: int) -> bool:
    return db.ejecutar("DELETE FROM citas WHERE com_id = ? AND id = ?", (str(com_id), cita_id)).rowcount == 1
