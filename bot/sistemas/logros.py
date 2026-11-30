"""Logros: insignias que se desbloquean solas (100 mensajes, 10 aciertos de trivia, casarse...).

El catálogo está en bot/datos/logros.json: cada logro tiene un tipo (qué se mide) y una meta.
Después de cada mensaje se miran solo los logros que esa persona aún no tiene.
"""

from dataclasses import dataclass

from bot import datos


@dataclass(frozen=True)
class Logro:
    clave: str
    nombre: str
    descripcion: str
    tipo: str
    meta: int


def catalogo() -> list[Logro]:
    return [Logro(**logro) for logro in datos.cargar("logros")["logros"]]


#cómo se mide cada tipo de logro: una consulta que devuelve un número para (comunidad, usuario)
_MEDIDAS = {
    "mensajes": "SELECT mensajes AS n FROM usuarios WHERE com_id = ? AND user_id = ?",
    "trivia": "SELECT aciertos_trivia AS n FROM usuarios WHERE com_id = ? AND user_id = ?",
    "gracias": "SELECT gracias AS n FROM usuarios WHERE com_id = ? AND user_id = ?",
    "esmeraldas": "SELECT esmeraldas AS n FROM usuarios WHERE com_id = ? AND user_id = ?",
    "herramientas": "SELECT COUNT(*) AS n FROM herramientas WHERE com_id = ? AND user_id = ?",
    "racha": "SELECT racha AS n FROM diario WHERE com_id = ? AND user_id = ?",
    "casado": "SELECT COUNT(*) AS n FROM parejas WHERE com_id = ? AND user_id = ?",
    "eventos": "SELECT COUNT(*) AS n FROM eventos_asistentes a JOIN eventos e ON e.id = a.evento_id "
               "WHERE e.com_id = ? AND a.user_id = ?",
}


def medir(db, com_id, user_id: str, tipo: str) -> int:
    fila = db.fila(_MEDIDAS[tipo], (str(com_id), user_id))
    return int(fila["n"] or 0) if fila else 0


def conseguidos(db, com_id, user_id: str) -> set[str]:
    filas = db.filas("SELECT clave FROM logros WHERE com_id = ? AND user_id = ?", (str(com_id), user_id))
    return {f["clave"] for f in filas}


def revisar(db, com_id, user_id: str) -> list[Logro]:
    """Desbloquea los logros que ya cumple y aún no tenía. Devuelve los nuevos."""
    tiene = conseguidos(db, com_id, user_id)
    nuevos = []
    medidas: dict[str, int] = {}
    for logro in catalogo():
        if logro.clave in tiene:
            continue
        if logro.tipo not in medidas:
            medidas[logro.tipo] = medir(db, com_id, user_id, logro.tipo)
        if medidas[logro.tipo] >= logro.meta:
            cursor = db.ejecutar("INSERT OR IGNORE INTO logros (com_id, user_id, clave, cuando) VALUES (?, ?, ?, ?)",
                                 (str(com_id), user_id, logro.clave, db.ahora()))
            if cursor.rowcount == 1:
                nuevos.append(logro)
    return nuevos
