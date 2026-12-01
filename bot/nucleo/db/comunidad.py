"""Miembros vistos (bienvenida en el muro) y cumpleaños."""

from dataclasses import dataclass

from bot.nucleo.db.conexion import Conexion


@dataclass(frozen=True)
class Cumple:
    com_id: str
    user_id: str
    nickname: str | None
    dia: int
    mes: int
    chat_id: str
    felicitado_anio: int


class ConsultasComunidad(Conexion):
    """Miembros vistos y cumpleaños."""

    #miembros vistos (para la bienvenida en el muro)

    def comunidad_vista(self, com_id) -> bool:
        """True si ya se ha mirado alguna vez la lista de miembros de esta comunidad."""
        fila = self._con.execute(
            "SELECT 1 FROM miembros_vistos WHERE com_id = ? LIMIT 1", (str(com_id),)
        ).fetchone()
        return fila is not None

    def miembros_no_vistos(self, com_id, user_ids: list[str]) -> set[str]:
        if not user_ids:
            return set()
        marcas = ",".join("?" * len(user_ids))
        filas = self._con.execute(
            f"SELECT user_id FROM miembros_vistos WHERE com_id = ? AND user_id IN ({marcas})",
            (str(com_id), *user_ids),
        ).fetchall()
        return set(user_ids) - {f["user_id"] for f in filas}

    def marcar_miembros_vistos(self, com_id, user_ids: list[str]) -> None:
        ahora = int(self._reloj())
        with self._con:
            self._con.executemany(
                "INSERT OR IGNORE INTO miembros_vistos (com_id, user_id, visto) VALUES (?, ?, ?)",
                [(str(com_id), uid, ahora) for uid in user_ids],
            )

    #cumpleaños

    def guardar_cumple(self, com_id, user_id: str, nickname: str | None, dia: int, mes: int,
                       chat_id: str) -> None:
        #si ya tenía uno, se cambia, pero se recuerda si ya se le felicitó este año: así no se
        #puede pedir una felicitación tras otra cambiando la fecha
        with self._con:
            self._con.execute(
                """
                INSERT INTO cumpleanos (com_id, user_id, nickname, dia, mes, chat_id)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (com_id, user_id) DO UPDATE SET
                    nickname = excluded.nickname, dia = excluded.dia, mes = excluded.mes,
                    chat_id = excluded.chat_id
                """,
                (str(com_id), user_id, nickname, dia, mes, chat_id),
            )

    def cumple(self, com_id, user_id: str) -> Cumple | None:
        fila = self._con.execute(
            "SELECT * FROM cumpleanos WHERE com_id = ? AND user_id = ?", (str(com_id), user_id)
        ).fetchone()
        return Cumple(**dict(fila)) if fila else None

    def borrar_cumple(self, com_id, user_id: str) -> bool:
        with self._con:
            cursor = self._con.execute(
                "DELETE FROM cumpleanos WHERE com_id = ? AND user_id = ?", (str(com_id), user_id)
            )
        return cursor.rowcount == 1

    def cumples(self, com_id) -> list[Cumple]:
        filas = self._con.execute(
            "SELECT * FROM cumpleanos WHERE com_id = ?", (str(com_id),)
        ).fetchall()
        return [Cumple(**dict(f)) for f in filas]

    def cumples_sin_felicitar(self, anio: int) -> list[Cumple]:
        """Los de todas las comunidades que aún no se han felicitado este año."""
        filas = self._con.execute(
            "SELECT * FROM cumpleanos WHERE felicitado_anio < ?", (anio,)
        ).fetchall()
        return [Cumple(**dict(f)) for f in filas]

    def marcar_felicitado(self, com_id, user_id: str, anio: int) -> bool:
        """False si ya estaba felicitado este año (así no se felicita dos veces)."""
        with self._con:
            cursor = self._con.execute(
                "UPDATE cumpleanos SET felicitado_anio = ? "
                "WHERE com_id = ? AND user_id = ? AND felicitado_anio < ?",
                (anio, str(com_id), user_id, anio),
            )
        return cursor.rowcount == 1
