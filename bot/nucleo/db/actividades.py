"""Sorteos y recordatorios."""

from dataclasses import dataclass

from bot.nucleo.db.conexion import Conexion


@dataclass(frozen=True)
class Sorteo:
    id: int
    com_id: str
    chat_id: str
    premio: str
    autor_id: str
    ganadores: int
    termina: int
    abierto: int


@dataclass(frozen=True)
class Recordatorio:
    id: int
    com_id: str
    chat_id: str
    user_id: str
    nickname: str | None
    texto: str
    cuando: int
    enviado: int


class ConsultasActividades(Conexion):
    """Sorteos y recordatorios."""

    #sorteos

    def crear_sorteo(self, com_id, chat_id: str, premio: str, autor_id: str, ganadores: int,
                     termina: int) -> Sorteo:
        with self._con:
            cursor = self._con.execute(
                "INSERT INTO sorteos (com_id, chat_id, premio, autor_id, ganadores, termina) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (str(com_id), chat_id, premio, autor_id, ganadores, termina),
            )
        sorteo = self._sorteo(cursor.lastrowid or 0)
        #se acaba de guardar: tiene que estar
        assert sorteo is not None
        return sorteo

    def _sorteo(self, sorteo_id: int) -> Sorteo | None:
        fila = self._con.execute("SELECT * FROM sorteos WHERE id = ?", (sorteo_id,)).fetchone()
        return Sorteo(**dict(fila)) if fila else None

    def sorteo_abierto(self, com_id, chat_id: str) -> Sorteo | None:
        fila = self._con.execute(
            "SELECT * FROM sorteos WHERE com_id = ? AND chat_id = ? AND abierto = 1",
            (str(com_id), chat_id),
        ).fetchone()
        return Sorteo(**dict(fila)) if fila else None

    def participar(self, sorteo_id: int, user_id: str, nickname: str | None) -> bool:
        """Apunta a alguien. False si ya estaba apuntado."""
        with self._con:
            cursor = self._con.execute(
                "INSERT OR IGNORE INTO participantes (sorteo_id, user_id, nickname) VALUES (?, ?, ?)",
                (sorteo_id, user_id, nickname),
            )
        return cursor.rowcount == 1

    def participantes(self, sorteo_id: int) -> list[tuple[str, str | None]]:
        filas = self._con.execute(
            "SELECT user_id, nickname FROM participantes WHERE sorteo_id = ? ORDER BY rowid",
            (sorteo_id,),
        ).fetchall()
        return [(f["user_id"], f["nickname"]) for f in filas]

    def sorteos_vencidos(self, ahora: int) -> list[Sorteo]:
        filas = self._con.execute(
            "SELECT * FROM sorteos WHERE abierto = 1 AND termina <= ?", (ahora,)
        ).fetchall()
        return [Sorteo(**dict(f)) for f in filas]

    def cerrar_sorteo(self, sorteo_id: int) -> bool:
        """Lo marca como cerrado. False si ya lo estaba (así no se sortea dos veces)."""
        with self._con:
            cursor = self._con.execute(
                "UPDATE sorteos SET abierto = 0 WHERE id = ? AND abierto = 1", (sorteo_id,)
            )
        return cursor.rowcount == 1

    #recordatorios

    def crear_recordatorio(self, com_id, chat_id: str, user_id: str, nickname: str | None,
                           texto: str, cuando: int) -> Recordatorio:
        with self._con:
            cursor = self._con.execute(
                "INSERT INTO recordatorios (com_id, chat_id, user_id, nickname, texto, cuando) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (str(com_id), chat_id, user_id, nickname, texto, cuando),
            )
        fila = self._con.execute("SELECT * FROM recordatorios WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return Recordatorio(**dict(fila))

    def recordatorios_pendientes(self, com_id, user_id: str) -> list[Recordatorio]:
        """Los que aún no se han enviado, del más próximo al más lejano."""
        filas = self._con.execute(
            "SELECT * FROM recordatorios WHERE com_id = ? AND user_id = ? AND enviado = 0 "
            "ORDER BY cuando, id",
            (str(com_id), user_id),
        ).fetchall()
        return [Recordatorio(**dict(f)) for f in filas]

    def recordatorios_vencidos(self, ahora: int) -> list[Recordatorio]:
        filas = self._con.execute(
            "SELECT * FROM recordatorios WHERE enviado = 0 AND cuando <= ? ORDER BY cuando", (ahora,)
        ).fetchall()
        return [Recordatorio(**dict(f)) for f in filas]

    def marcar_recordatorio_enviado(self, recordatorio_id: int) -> bool:
        """False si ya estaba enviado (así no se manda dos veces)."""
        with self._con:
            cursor = self._con.execute(
                "UPDATE recordatorios SET enviado = 1 WHERE id = ? AND enviado = 0", (recordatorio_id,)
            )
        return cursor.rowcount == 1

    def borrar_recordatorio(self, recordatorio_id: int, user_id: str) -> bool:
        """Solo su dueño puede borrarlo."""
        with self._con:
            cursor = self._con.execute(
                "DELETE FROM recordatorios WHERE id = ? AND user_id = ? AND enviado = 0",
                (recordatorio_id, user_id),
            )
        return cursor.rowcount == 1
