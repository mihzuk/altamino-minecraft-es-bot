"""Base de datos del bot (SQLite). Guarda lo que el bot necesita recordar entre arranques."""

import os
import sqlite3
import time
from dataclasses import dataclass

#cada vez que cambie la estructura de las tablas, se añade un paso aquí y nunca se borran los viejos
MIGRACIONES = [
    """
    CREATE TABLE usuarios (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        nickname TEXT,
        primera_vez INTEGER NOT NULL,
        ultimo_mensaje INTEGER NOT NULL,
        mensajes INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (com_id, user_id)
    );
    """,
    #2: el último nivel nativo de AltAmino que vio el bot, para anunciar cuando alguien sube
    "ALTER TABLE usuarios ADD COLUMN nivel INTEGER;",
    #3: aciertos en la trivia de Minecraft
    "ALTER TABLE usuarios ADD COLUMN aciertos_trivia INTEGER NOT NULL DEFAULT 0;",
    #4: sorteos y sus participantes (se guardan para que un reinicio no los pierda)
    """
    CREATE TABLE sorteos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        com_id TEXT NOT NULL,
        chat_id TEXT NOT NULL,
        premio TEXT NOT NULL,
        autor_id TEXT NOT NULL,
        ganadores INTEGER NOT NULL,
        termina INTEGER NOT NULL,
        abierto INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE participantes (
        sorteo_id INTEGER NOT NULL REFERENCES sorteos(id),
        user_id TEXT NOT NULL,
        nickname TEXT,
        PRIMARY KEY (sorteo_id, user_id)
    );
    """,
    #5: recordatorios (también se guardan para sobrevivir a un reinicio)
    """
    CREATE TABLE recordatorios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        com_id TEXT NOT NULL,
        chat_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        nickname TEXT,
        texto TEXT NOT NULL,
        cuando INTEGER NOT NULL,
        enviado INTEGER NOT NULL DEFAULT 0
    );
    """,
    #6: miembros de la comunidad que ya se han visto, para dar la bienvenida solo a los nuevos
    """
    CREATE TABLE miembros_vistos (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        visto INTEGER NOT NULL,
        PRIMARY KEY (com_id, user_id)
    );
    """,
]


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
class Usuario:
    com_id: str
    user_id: str
    nickname: str | None
    primera_vez: int
    ultimo_mensaje: int
    mensajes: int
    nivel: int | None = None
    aciertos_trivia: int = 0


class BaseDeDatos:
    def __init__(self, ruta: str = ":memory:", reloj=None):
        if ruta != ":memory:":
            carpeta = os.path.dirname(ruta)
            if carpeta:
                os.makedirs(carpeta, exist_ok=True)
        self._con = sqlite3.connect(ruta)
        self._con.row_factory = sqlite3.Row
        #el reloj se puede cambiar en las pruebas
        self._reloj = reloj or time.time
        self._migrar()

    def _migrar(self) -> None:
        #user_version guarda cuántas migraciones se han aplicado ya
        version = self._con.execute("PRAGMA user_version").fetchone()[0]
        for numero, sql in enumerate(MIGRACIONES[version:], start=version + 1):
            with self._con:
                self._con.executescript(sql)
                self._con.execute(f"PRAGMA user_version = {numero}")

    def cerrar(self) -> None:
        self._con.close()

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
        return self.usuario(com_id, user_id).aciertos_trivia

    def usuario(self, com_id, user_id: str) -> Usuario | None:
        fila = self._con.execute(
            "SELECT * FROM usuarios WHERE com_id = ? AND user_id = ?", (str(com_id), user_id)
        ).fetchone()
        return Usuario(**dict(fila)) if fila else None

    def mejores(self, com_id, columna: str, cantidad: int) -> list[Usuario]:
        """Los usuarios con más mensajes o más aciertos, de mayor a menor."""
        #la columna no puede venir de fuera: solo estas dos
        if columna not in ("mensajes", "aciertos_trivia"):
            raise ValueError(f"columna no válida: {columna}")
        filas = self._con.execute(
            f"SELECT * FROM usuarios WHERE com_id = ? AND {columna} > 0 "
            f"ORDER BY {columna} DESC, primera_vez ASC LIMIT ?",
            (str(com_id), cantidad),
        ).fetchall()
        return [Usuario(**dict(f)) for f in filas]

    #sorteos

    def crear_sorteo(self, com_id, chat_id: str, premio: str, autor_id: str, ganadores: int,
                     termina: int) -> Sorteo:
        with self._con:
            cursor = self._con.execute(
                "INSERT INTO sorteos (com_id, chat_id, premio, autor_id, ganadores, termina) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (str(com_id), chat_id, premio, autor_id, ganadores, termina),
            )
        return self._sorteo(cursor.lastrowid)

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

    def contar_usuarios(self, com_id) -> int:
        fila = self._con.execute(
            "SELECT COUNT(*) FROM usuarios WHERE com_id = ?", (str(com_id),)
        ).fetchone()
        return fila[0]
