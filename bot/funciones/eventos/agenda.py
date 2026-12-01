"""Eventos de la comunidad: el staff los crea con !evento, la gente se apunta con !voy y Bigotes
avisa un día antes, una hora antes y al empezar, mencionando a los apuntados.

Las fechas se escriben con la hora de la comunidad (BOT_ZONA_HORARIA / !config zona-horaria).
"""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from bot.nucleo import tiempo

MAX_EVENTOS = 10
MAX_TITULO = 80
#como mucho a tantos apuntados se menciona en cada aviso (para que el mensaje no sea enorme)
MAX_MENCIONES = 30
#los avisos: (nivel, segundos antes de empezar)
AVISO_DIA, AVISO_HORA, AVISO_EMPIEZA = 1, 2, 3
ANTES = {AVISO_DIA: 86400, AVISO_HORA: 3600, AVISO_EMPIEZA: 0}
#si el bot estuvo apagado y el evento empezó hace más de esto, ya no se avisa
TARDE = 3600

_FECHA = re.compile(r"^(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?$")
_HORA = re.compile(r"^(\d{1,2})[:.h](\d{2})$")


@dataclass(frozen=True)
class Evento:
    id: int
    com_id: str
    chat_id: str
    titulo: str
    cuando: int
    creador_id: str
    avisos: int
    cancelado: int


def leer_cuando(fecha: str, hora: str, ahora: datetime | None = None) -> datetime | None:
    """"5/12" y "18:00" -> el próximo 5 de diciembre a las 18:00, con la hora de la comunidad.
    None si no se entiende o ya ha pasado."""
    ahora = ahora or tiempo.ahora()
    f, h = _FECHA.match(fecha.strip()), _HORA.match(hora.strip().lower())
    if not f or not h:
        return None
    dia, mes = int(f.group(1)), int(f.group(2))
    anio = int(f.group(3)) if f.group(3) else ahora.year
    if anio < 100:
        anio += 2000
    try:
        cuando = ahora.replace(year=anio, month=mes, day=dia, hour=int(h.group(1)), minute=int(h.group(2)),
                               second=0, microsecond=0)
    except ValueError:
        return None
    #sin año, si ya pasó este año se entiende el que viene
    if cuando <= ahora and not f.group(3):
        try:
            cuando = cuando.replace(year=anio + 1)
        except ValueError:
            return None
    if cuando <= ahora or cuando - ahora > timedelta(days=366):
        return None
    return cuando


def nivel_de_aviso(cuando: int, ahora: int) -> int:
    """Qué aviso toca ya: 0 ninguno, 1 el del día antes, 2 el de la hora antes, 3 el de empezar."""
    falta = cuando - ahora
    for nivel in (AVISO_EMPIEZA, AVISO_HORA, AVISO_DIA):
        if falta <= ANTES[nivel]:
            return nivel
    return 0


def _evento(fila) -> Evento:
    return Evento(**dict(fila))


def crear(db, com_id, chat_id: str, titulo: str, cuando: int, creador_id: str) -> Evento:
    #los avisos que ya habrían tocado al crearlo no se mandan (un evento para dentro de media hora
    #no avisa de "queda una hora")
    avisos = nivel_de_aviso(cuando, db.ahora())
    cursor = db.ejecutar(
        "INSERT INTO eventos (com_id, chat_id, titulo, cuando, creador_id, avisos) VALUES (?, ?, ?, ?, ?, ?)",
        (str(com_id), chat_id, titulo, cuando, creador_id, avisos),
    )
    evento = obtener(db, com_id, cursor.lastrowid)
    #se acaba de guardar: tiene que estar
    assert evento is not None
    return evento


def obtener(db, com_id, evento_id: int) -> Evento | None:
    fila = db.fila("SELECT * FROM eventos WHERE com_id = ? AND id = ?", (str(com_id), evento_id))
    return _evento(fila) if fila else None


def proximos(db, com_id) -> list[Evento]:
    """Los que aún no han empezado, del más cercano al más lejano."""
    filas = db.filas(
        "SELECT * FROM eventos WHERE com_id = ? AND cancelado = 0 AND cuando > ? ORDER BY cuando LIMIT ?",
        (str(com_id), db.ahora(), MAX_EVENTOS),
    )
    return [_evento(f) for f in filas]


def cancelar(db, com_id, evento_id: int) -> Evento | None:
    evento = obtener(db, com_id, evento_id)
    if evento is None or evento.cancelado:
        return None
    db.ejecutar("UPDATE eventos SET cancelado = 1 WHERE id = ?", (evento_id,))
    return evento


def apuntar(db, evento_id: int, user_id: str, nickname: str | None) -> bool:
    """False si ya estaba apuntado."""
    cursor = db.ejecutar(
        "INSERT OR IGNORE INTO eventos_asistentes (evento_id, user_id, nickname) VALUES (?, ?, ?)",
        (evento_id, user_id, nickname),
    )
    return cursor.rowcount == 1


def desapuntar(db, evento_id: int, user_id: str) -> bool:
    cursor = db.ejecutar("DELETE FROM eventos_asistentes WHERE evento_id = ? AND user_id = ?", (evento_id, user_id))
    return cursor.rowcount == 1


def asistentes(db, evento_id: int) -> list[tuple[str, str | None]]:
    filas = db.filas("SELECT user_id, nickname FROM eventos_asistentes WHERE evento_id = ? ORDER BY rowid",
                     (evento_id,))
    return [(f["user_id"], f["nickname"]) for f in filas]


def avisos_pendientes(db) -> list[tuple[Evento, int]]:
    """Los avisos que tocan ya, en todas las comunidades. Cada uno queda marcado como hecho antes
    de devolverlo, para no mandarlo dos veces. Si el bot estuvo apagado, solo se manda el último
    aviso que toque (no los tres de golpe), y ninguno si el evento empezó hace rato."""
    ahora = db.ahora()
    pendientes = []
    for fila in db.filas("SELECT * FROM eventos WHERE cancelado = 0 AND avisos < ? AND cuando - ? <= ?",
                         (AVISO_EMPIEZA, ahora, ANTES[AVISO_DIA])):
        evento = _evento(fila)
        nivel = nivel_de_aviso(evento.cuando, ahora)
        if nivel <= evento.avisos:
            continue
        cursor = db.ejecutar("UPDATE eventos SET avisos = ? WHERE id = ? AND avisos < ?", (nivel, evento.id, nivel))
        if cursor.rowcount == 1 and ahora - evento.cuando < TARDE:
            pendientes.append((evento, nivel))
    return pendientes
