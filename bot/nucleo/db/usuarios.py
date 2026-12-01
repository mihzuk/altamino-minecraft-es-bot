"""Usuarios: mensajes, niveles, aciertos de trivia, rankings propios y !gracias."""

from dataclasses import dataclass, fields

from bot.nucleo.db.conexion import Conexion


@dataclass(frozen=True)
class Usuario:
    com_id: str
    user_id: str
    nickname: str | None
    primera_vez: int
    ultimo_mensaje: int
    mensajes: int
    nivel: int | None = None
    aciertos_trivia: int = 0
    gracias: int = 0
    esmeraldas: int = 0


#la tabla tiene columnas viejas que ya no se usan (titulo y mascota, ahora en "equipado"):
#el Usuario se crea solo con las columnas que conoce
_CAMPOS = tuple(campo.name for campo in fields(Usuario))


def _usuario(fila) -> Usuario:
    return Usuario(**{campo: fila[campo] for campo in _CAMPOS})


class ConsultasUsuarios(Conexion):
    """Lo que se guarda de cada miembro."""

    def registrar_mensaje(self, com_id, user_id: str, nickname: str | None) -> None:
        """Cuenta un mensaje del usuario y actualiza su nick."""
        ahora = int(self._reloj())
        with self._con:
            self._con.execute(
                """
                INSERT INTO usuarios (com_id, user_id, nickname, primera_vez, ultimo_mensaje, mensajes)
                VALUES (?, ?, ?, ?, ?, 1)
                ON CONFLICT (com_id, user_id) DO UPDATE SET
                    nickname = COALESCE(excluded.nickname, usuarios.nickname),
                    ultimo_mensaje = excluded.ultimo_mensaje,
                    mensajes = usuarios.mensajes + 1
                """,
                (str(com_id), user_id, nickname, ahora, ahora),
            )

    def actualizar_nivel(self, com_id, user_id: str, nivel: int) -> int | None:
        """Guarda el nivel nativo del usuario y devuelve el que tenía antes (None si no se sabía)."""
        with self._con:
            fila = self._con.execute(
                "SELECT nivel FROM usuarios WHERE com_id = ? AND user_id = ?", (str(com_id), user_id)
            ).fetchone()
            self._con.execute(
                "UPDATE usuarios SET nivel = ? WHERE com_id = ? AND user_id = ?",
                (nivel, str(com_id), user_id),
            )
        return fila["nivel"] if fila else None

    def sumar_acierto_trivia(self, com_id, user_id: str, nickname: str | None) -> int:
        """Suma un acierto y devuelve el total del usuario."""
        ahora = int(self._reloj())
        with self._con:
            self._con.execute(
                """
                INSERT INTO usuarios (com_id, user_id, nickname, primera_vez, ultimo_mensaje,
                                      mensajes, aciertos_trivia)
                VALUES (?, ?, ?, ?, ?, 0, 1)
                ON CONFLICT (com_id, user_id) DO UPDATE SET
                    aciertos_trivia = usuarios.aciertos_trivia + 1
                """,
                (str(com_id), user_id, nickname, ahora, ahora),
            )
        usuario = self.usuario(com_id, user_id)
        #se acaba de guardar: tiene que estar
        assert usuario is not None
        return usuario.aciertos_trivia

    def usuario(self, com_id, user_id: str) -> Usuario | None:
        fila = self._con.execute(
            "SELECT * FROM usuarios WHERE com_id = ? AND user_id = ?", (str(com_id), user_id)
        ).fetchone()
        return _usuario(fila) if fila else None

    def mejores(self, com_id, columna: str, cantidad: int) -> list[Usuario]:
        """Los usuarios con más mensajes o más aciertos, de mayor a menor."""
        #la columna no puede venir de fuera: solo estas
        if columna not in ("mensajes", "aciertos_trivia", "gracias", "esmeraldas"):
            raise ValueError(f"columna no válida: {columna}")
        filas = self._con.execute(
            f"SELECT * FROM usuarios WHERE com_id = ? AND {columna} > 0 "
            f"ORDER BY {columna} DESC, primera_vez ASC LIMIT ?",
            (str(com_id), cantidad),
        ).fetchall()
        return [_usuario(f) for f in filas]

    def contar_usuarios(self, com_id) -> int:
        fila = self._con.execute(
            "SELECT COUNT(*) FROM usuarios WHERE com_id = ?", (str(com_id),)
        ).fetchone()
        return fila[0]

    #agradecimientos (!gracias)

    def gracias_dadas_hoy(self, com_id, de_id: str, dia: str) -> list[str]:
        """A quién ha dado las gracias hoy esta persona."""
        filas = self._con.execute(
            "SELECT para_id FROM gracias_dadas WHERE com_id = ? AND de_id = ? AND dia = ?",
            (str(com_id), de_id, dia),
        ).fetchall()
        return [f["para_id"] for f in filas]

    def dar_gracias(self, com_id, de_id: str, para_id: str, para_nick: str | None,
                    dia: str) -> int | None:
        """Suma un punto a para_id y devuelve su total. None si ya se lo había dado hoy."""
        ahora = int(self._reloj())
        with self._con:
            cursor = self._con.execute(
                "INSERT OR IGNORE INTO gracias_dadas (com_id, de_id, para_id, dia) VALUES (?, ?, ?, ?)",
                (str(com_id), de_id, para_id, dia),
            )
            if cursor.rowcount != 1:
                return None
            #puede que Bigotes aún no le haya visto escribir: entonces se apunta sin mensajes
            self._con.execute(
                """
                INSERT INTO usuarios (com_id, user_id, nickname, primera_vez, ultimo_mensaje,
                                      mensajes, gracias)
                VALUES (?, ?, ?, ?, ?, 0, 1)
                ON CONFLICT (com_id, user_id) DO UPDATE SET
                    nickname = COALESCE(usuarios.nickname, excluded.nickname),
                    gracias = usuarios.gracias + 1
                """,
                (str(com_id), para_id, para_nick, ahora, ahora),
            )
        usuario = self.usuario(com_id, para_id)
        assert usuario is not None
        return usuario.gracias
