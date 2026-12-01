"""!afk: quien se ausenta lo dice, Bigotes avisa a quien le mencione y, al volver, le cuenta
quién le buscó."""

from dataclasses import dataclass

MAX_MOTIVO = 100
#como mucho se recuerdan tantas menciones por persona
MAX_MENCIONES = 20


@dataclass(frozen=True)
class Ausencia:
    motivo: str | None
    desde: int


def irse(db, com_id, user_id: str, motivo: str | None) -> None:
    motivo = " ".join((motivo or "").split())[:MAX_MOTIVO] or None
    db.ejecutar("INSERT INTO afk (com_id, user_id, motivo, desde) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (com_id, user_id) DO UPDATE SET motivo = excluded.motivo, desde = excluded.desde",
                (str(com_id), user_id, motivo, db.ahora()))
    db.ejecutar("DELETE FROM afk_menciones WHERE com_id = ? AND user_id = ?", (str(com_id), user_id))


def ausencia(db, com_id, user_id: str) -> Ausencia | None:
    fila = db.fila("SELECT motivo, desde FROM afk WHERE com_id = ? AND user_id = ?", (str(com_id), user_id))
    return Ausencia(fila["motivo"], fila["desde"]) if fila else None


def apuntar_mencion(db, com_id, user_id: str, de_nick: str | None) -> None:
    """Alguien ha mencionado a una persona que está AFK."""
    total = db.fila("SELECT COUNT(*) AS n FROM afk_menciones WHERE com_id = ? AND user_id = ?",
                    (str(com_id), user_id))["n"]
    if total < MAX_MENCIONES:
        db.ejecutar("INSERT INTO afk_menciones (com_id, user_id, de_nick, cuando) VALUES (?, ?, ?, ?)",
                    (str(com_id), user_id, de_nick, db.ahora()))


def volver(db, com_id, user_id: str) -> tuple[Ausencia, list[str]] | None:
    """Quita el AFK. Devuelve la ausencia y quién le buscó (sin repetir), o None si no estaba AFK."""
    estaba = ausencia(db, com_id, user_id)
    if estaba is None:
        return None
    filas = db.filas("SELECT de_nick FROM afk_menciones WHERE com_id = ? AND user_id = ? ORDER BY cuando",
                     (str(com_id), user_id))
    db.ejecutar("DELETE FROM afk WHERE com_id = ? AND user_id = ?", (str(com_id), user_id))
    db.ejecutar("DELETE FROM afk_menciones WHERE com_id = ? AND user_id = ?", (str(com_id), user_id))
    vistos = []
    for f in filas:
        if f["de_nick"] not in vistos:
            vistos.append(f["de_nick"])
    return estaba, vistos
