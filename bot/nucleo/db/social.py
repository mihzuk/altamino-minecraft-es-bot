"""Bloqueos del roleplay y matrimonios."""

import sqlite3
from dataclasses import dataclass

from bot.nucleo.db.conexion import Conexion


@dataclass(frozen=True)
class Pareja:
    com_id: str
    user_id: str
    pareja_id: str
    pareja_nick: str | None
    desde: int


class ConsultasSociales(Conexion):
    """Bloqueos del roleplay y matrimonios."""

    #bloqueos de roleplay

    def bloquear_roleplay(self, com_id, user_id: str, bloqueado_id: str) -> bool:
        """False si ya estaba bloqueado."""
        with self._con:
            cursor = self._con.execute(
                "INSERT OR IGNORE INTO roleplay_bloqueos (com_id, user_id, bloqueado_id) "
                "VALUES (?, ?, ?)",
                (str(com_id), user_id, bloqueado_id),
            )
        return cursor.rowcount == 1

    def desbloquear_roleplay(self, com_id, user_id: str, bloqueado_id: str) -> bool:
        """False si no estaba bloqueado."""
        with self._con:
            cursor = self._con.execute(
                "DELETE FROM roleplay_bloqueos WHERE com_id = ? AND user_id = ? AND bloqueado_id = ?",
                (str(com_id), user_id, bloqueado_id),
            )
        return cursor.rowcount == 1

    def roleplay_bloqueado(self, com_id, user_id: str, de_id: str) -> bool:
        """True si user_id no quiere recibir roleplay de de_id."""
        fila = self._con.execute(
            "SELECT 1 FROM roleplay_bloqueos WHERE com_id = ? AND user_id = ? AND bloqueado_id = ?",
            (str(com_id), user_id, de_id),
        ).fetchone()
        return fila is not None

    #matrimonios

    def pareja(self, com_id, user_id: str) -> Pareja | None:
        fila = self._con.execute(
            "SELECT * FROM parejas WHERE com_id = ? AND user_id = ?", (str(com_id), user_id)
        ).fetchone()
        return Pareja(**dict(fila)) if fila else None

    def casar(self, com_id, a_id: str, a_nick: str | None, b_id: str, b_nick: str | None) -> bool:
        """False si alguno de los dos ya está casado."""
        ahora = int(self._reloj())
        try:
            with self._con:
                self._con.executemany(
                    "INSERT INTO parejas (com_id, user_id, pareja_id, pareja_nick, desde) "
                    "VALUES (?, ?, ?, ?, ?)",
                    [(str(com_id), a_id, b_id, b_nick, ahora), (str(com_id), b_id, a_id, a_nick, ahora)],
                )
        except sqlite3.IntegrityError:
            return False
        return True

    def divorciar(self, com_id, user_id: str) -> Pareja | None:
        """Separa a la pareja y devuelve con quién estaba casado (None si no lo estaba)."""
        pareja = self.pareja(com_id, user_id)
        if pareja is None:
            return None
        with self._con:
            self._con.execute(
                "DELETE FROM parejas WHERE com_id = ? AND user_id IN (?, ?)",
                (str(com_id), user_id, pareja.pareja_id),
            )
        return pareja
