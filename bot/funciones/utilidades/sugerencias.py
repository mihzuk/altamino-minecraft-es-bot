"""!sugerir: las ideas de la comunidad llegan al chat del staff con un número, y el staff las
acepta o rechaza avisando a quien la hizo."""

from dataclasses import dataclass

MAX_TEXTO = 500
#como mucho tantas sugerencias pendientes por persona, para que no se abuse
MAX_PENDIENTES = 3
#clave de ajustes con el chat donde llegan las sugerencias de cada comunidad
CLAVE_CHAT = "sugerencias_chat:"
PENDIENTE, ACEPTADA, RECHAZADA = "pendiente", "aceptada", "rechazada"


@dataclass(frozen=True)
class Sugerencia:
    id: int
    com_id: str
    user_id: str
    nickname: str | None
    chat_id: str
    texto: str
    estado: str
    creada: int


def _sugerencia(fila) -> Sugerencia:
    return Sugerencia(**dict(fila))


def _sugerencia_o_nada(fila) -> Sugerencia | None:
    return _sugerencia(fila) if fila else None


def crear(db, com_id, user_id: str, nickname: str | None, chat_id: str, texto: str) -> Sugerencia | None:
    """None si el texto no vale o ya tiene demasiadas pendientes."""
    texto = " ".join((texto or "").split())
    if not texto or len(texto) > MAX_TEXTO:
        return None
    if len(pendientes(db, com_id, user_id)) >= MAX_PENDIENTES:
        return None
    cursor = db.ejecutar("INSERT INTO sugerencias (com_id, user_id, nickname, chat_id, texto, creada) "
                         "VALUES (?, ?, ?, ?, ?, ?)", (str(com_id), user_id, nickname, chat_id, texto, db.ahora()))
    return obtener(db, com_id, cursor.lastrowid)


def obtener(db, com_id, sugerencia_id: int) -> Sugerencia | None:
    return _sugerencia_o_nada(db.fila("SELECT * FROM sugerencias WHERE com_id = ? AND id = ?", (str(com_id), sugerencia_id)))


def pendientes(db, com_id, user_id: str | None = None) -> list[Sugerencia]:
    if user_id:
        filas = db.filas("SELECT * FROM sugerencias WHERE com_id = ? AND user_id = ? AND estado = ? ORDER BY id",
                         (str(com_id), user_id, PENDIENTE))
    else:
        filas = db.filas("SELECT * FROM sugerencias WHERE com_id = ? AND estado = ? ORDER BY id LIMIT 15",
                         (str(com_id), PENDIENTE))
    return [_sugerencia(f) for f in filas]


def resolver(db, com_id, sugerencia_id: int, estado: str) -> Sugerencia | None:
    """La acepta o la rechaza. None si no existe o ya estaba resuelta."""
    cursor = db.ejecutar("UPDATE sugerencias SET estado = ? WHERE com_id = ? AND id = ? AND estado = ?",
                         (estado, str(com_id), sugerencia_id, PENDIENTE))
    return obtener(db, com_id, sugerencia_id) if cursor.rowcount == 1 else None


def chat_del_staff(db, com_id) -> str | None:
    return db.ajuste(CLAVE_CHAT + str(com_id))


def poner_chat_del_staff(db, com_id, chat_id: str | None) -> None:
    db.guardar_ajuste(CLAVE_CHAT + str(com_id), chat_id)
