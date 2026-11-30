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
    #7: cumpleaños (día y mes, nunca el año) y el chat donde se felicita
    """
    CREATE TABLE cumpleanos (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        nickname TEXT,
        dia INTEGER NOT NULL,
        mes INTEGER NOT NULL,
        chat_id TEXT NOT NULL,
        felicitado_anio INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (com_id, user_id)
    );
    """,
    #8: puntos de agradecimiento entre miembros (!gracias) y quién se los dio cada día
    """
    ALTER TABLE usuarios ADD COLUMN gracias INTEGER NOT NULL DEFAULT 0;
    CREATE TABLE gracias_dadas (
        com_id TEXT NOT NULL,
        de_id TEXT NOT NULL,
        para_id TEXT NOT NULL,
        dia TEXT NOT NULL,
        PRIMARY KEY (com_id, de_id, para_id, dia)
    );
    """,
    #9: quién no quiere recibir roleplay de quién (!bloquear)
    """
    CREATE TABLE roleplay_bloqueos (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        bloqueado_id TEXT NOT NULL,
        PRIMARY KEY (com_id, user_id, bloqueado_id)
    );
    """,
    #10: matrimonios (!casarse). Una fila por cada miembro de la pareja
    """
    CREATE TABLE parejas (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        pareja_id TEXT NOT NULL,
        pareja_nick TEXT,
        desde INTEGER NOT NULL,
        PRIMARY KEY (com_id, user_id)
    );
    """,
    #11: ajustes sueltos (clave -> valor), como la última versión de Minecraft vista
    #y los chats donde se avisa de las versiones nuevas
    """
    CREATE TABLE ajustes (
        clave TEXT PRIMARY KEY,
        valor TEXT
    );
    """,
    #12: economía: esmeraldas de cada uno, sus materiales, los tiempos de espera y el !diario
    """
    ALTER TABLE usuarios ADD COLUMN esmeraldas INTEGER NOT NULL DEFAULT 0;
    CREATE TABLE inventario (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        material TEXT NOT NULL,
        cantidad INTEGER NOT NULL,
        PRIMARY KEY (com_id, user_id, material)
    );
    CREATE TABLE esperas (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        accion TEXT NOT NULL,
        hasta INTEGER NOT NULL,
        PRIMARY KEY (com_id, user_id, accion)
    );
    CREATE TABLE diario (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        ultimo TEXT NOT NULL,
        racha INTEGER NOT NULL,
        PRIMARY KEY (com_id, user_id)
    );
    """,
    #13: economía, etapas 2 y 3: herramientas, compras de la tienda (título y mascota puestos),
    #ofertas del mercado y misiones del día
    """
    ALTER TABLE usuarios ADD COLUMN titulo TEXT;
    ALTER TABLE usuarios ADD COLUMN mascota TEXT;
    CREATE TABLE herramientas (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        herramienta TEXT NOT NULL,
        PRIMARY KEY (com_id, user_id, herramienta)
    );
    CREATE TABLE compras (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        articulo TEXT NOT NULL,
        PRIMARY KEY (com_id, user_id, articulo)
    );
    CREATE TABLE ofertas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        com_id TEXT NOT NULL,
        vendedor_id TEXT NOT NULL,
        vendedor_nick TEXT,
        material TEXT NOT NULL,
        cantidad INTEGER NOT NULL,
        precio INTEGER NOT NULL,
        creada INTEGER NOT NULL
    );
    CREATE TABLE misiones (
        com_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        dia TEXT NOT NULL,
        clave TEXT NOT NULL,
        progreso INTEGER NOT NULL DEFAULT 0,
        cobrada INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (com_id, user_id, dia, clave)
    );
    """,
    #14: eventos de la comunidad (!evento) y quién va (!voy). avisos: 0 ninguno, 1 el del día
    #antes, 2 el de la hora antes, 3 el de empezar
    """
    CREATE TABLE eventos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        com_id TEXT NOT NULL,
        chat_id TEXT NOT NULL,
        titulo TEXT NOT NULL,
        cuando INTEGER NOT NULL,
        creador_id TEXT NOT NULL,
        avisos INTEGER NOT NULL DEFAULT 0,
        cancelado INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE eventos_asistentes (
        evento_id INTEGER NOT NULL,
        user_id TEXT NOT NULL,
        nickname TEXT,
        PRIMARY KEY (evento_id, user_id)
    );
    """,
]


@dataclass(frozen=True)
class Oferta:
    id: int
    com_id: str
    vendedor_id: str
    vendedor_nick: str | None
    material: str
    cantidad: int
    precio: int
    creada: int


@dataclass(frozen=True)
class Pareja:
    com_id: str
    user_id: str
    pareja_id: str
    pareja_nick: str | None
    desde: int


@dataclass(frozen=True)
class Cumple:
    com_id: str
    user_id: str
    nickname: str | None
    dia: int
    mes: int
    chat_id: str
    felicitado_anio: int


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
    gracias: int = 0
    esmeraldas: int = 0
    titulo: str | None = None
    mascota: str | None = None


class _VentaImposible(Exception):
    """Para deshacer una venta a medias."""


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

    #consultas genéricas, para que cada función nueva lleve sus consultas en su propio módulo
    #(como bot/agenda.py) en vez de hacer crecer este archivo

    def ahora(self) -> int:
        return int(self._reloj())

    def fila(self, sql: str, parametros: tuple = ()) -> sqlite3.Row | None:
        return self._con.execute(sql, parametros).fetchone()

    def filas(self, sql: str, parametros: tuple = ()) -> list[sqlite3.Row]:
        return self._con.execute(sql, parametros).fetchall()

    def ejecutar(self, sql: str, parametros: tuple = ()) -> sqlite3.Cursor:
        """Una escritura, guardada al momento."""
        with self._con:
            return self._con.execute(sql, parametros)

    def copiar_a(self, ruta: str) -> None:
        """Copia la base de datos entera a otro archivo, aunque se esté usando (copia en caliente)."""
        destino = sqlite3.connect(ruta)
        try:
            with destino:
                self._con.backup(destino)
        finally:
            destino.close()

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
        #la columna no puede venir de fuera: solo estas
        if columna not in ("mensajes", "aciertos_trivia", "gracias", "esmeraldas"):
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
        return self.usuario(com_id, para_id).gracias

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

    #ajustes sueltos

    def ajuste(self, clave: str) -> str | None:
        fila = self._con.execute("SELECT valor FROM ajustes WHERE clave = ?", (clave,)).fetchone()
        return fila["valor"] if fila else None

    def guardar_ajuste(self, clave: str, valor: str | None) -> None:
        """Con valor None, se borra."""
        with self._con:
            if valor is None:
                self._con.execute("DELETE FROM ajustes WHERE clave = ?", (clave,))
            else:
                self._con.execute(
                    "INSERT INTO ajustes (clave, valor) VALUES (?, ?) "
                    "ON CONFLICT (clave) DO UPDATE SET valor = excluded.valor",
                    (clave, valor),
                )

    def ajustes_que_empiezan(self, prefijo: str) -> dict[str, str]:
        filas = self._con.execute(
            "SELECT clave, valor FROM ajustes WHERE substr(clave, 1, ?) = ?", (len(prefijo), prefijo)
        ).fetchall()
        return {f["clave"]: f["valor"] for f in filas}

    #economía

    def _sumar_esmeraldas(self, com_id, user_id: str, nickname: str | None, cantidad: int) -> None:
        #sin "with": se llama dentro de otra operación, para que todo vaya junto
        ahora = int(self._reloj())
        self._con.execute(
            """
            INSERT INTO usuarios (com_id, user_id, nickname, primera_vez, ultimo_mensaje,
                                  mensajes, esmeraldas)
            VALUES (?, ?, ?, ?, ?, 0, ?)
            ON CONFLICT (com_id, user_id) DO UPDATE SET
                esmeraldas = usuarios.esmeraldas + excluded.esmeraldas
            """,
            (str(com_id), user_id, nickname, ahora, ahora, cantidad),
        )

    def esmeraldas(self, com_id, user_id: str) -> int:
        usuario = self.usuario(com_id, user_id)
        return usuario.esmeraldas if usuario else 0

    def inventario(self, com_id, user_id: str) -> dict[str, int]:
        filas = self._con.execute(
            "SELECT material, cantidad FROM inventario WHERE com_id = ? AND user_id = ? "
            "AND cantidad > 0 ORDER BY material",
            (str(com_id), user_id),
        ).fetchall()
        return {f["material"]: f["cantidad"] for f in filas}

    def guardar_materiales(self, com_id, user_id: str, cosas: dict[str, int]) -> None:
        with self._con:
            self._poner_materiales(com_id, user_id, cosas)

    def vender(self, com_id, user_id: str, nickname: str | None,
               ventas: dict[str, tuple[int, int]]) -> int | None:
        """Vende materiales: {material: (cantidad, precio)}. Devuelve las esmeraldas ganadas,
        o None si no tiene tantos (entonces no se vende nada)."""
        total = sum(cantidad * precio for cantidad, precio in ventas.values())

        def operacion():
            for material, (cantidad, _) in ventas.items():
                self._quitar_material(com_id, user_id, material, cantidad)
            self._sumar_esmeraldas(com_id, user_id, nickname, total)

        return total if self._todo_o_nada(operacion) else None

    def _quitar_material(self, com_id, user_id: str, material: str, cantidad: int) -> None:
        #dentro de un "with": si no tiene tantos, la excepción lo deshace todo
        cursor = self._con.execute(
            "UPDATE inventario SET cantidad = cantidad - ? "
            "WHERE com_id = ? AND user_id = ? AND material = ? AND cantidad >= ?",
            (cantidad, str(com_id), user_id, material, cantidad),
        )
        if cursor.rowcount != 1:
            raise _VentaImposible

    def _quitar_esmeraldas(self, com_id, user_id: str, cantidad: int) -> None:
        cursor = self._con.execute(
            "UPDATE usuarios SET esmeraldas = esmeraldas - ? "
            "WHERE com_id = ? AND user_id = ? AND esmeraldas >= ?",
            (cantidad, str(com_id), user_id, cantidad),
        )
        if cursor.rowcount != 1:
            raise _VentaImposible

    def _poner_materiales(self, com_id, user_id: str, cosas: dict[str, int]) -> None:
        self._con.executemany(
            "INSERT INTO inventario (com_id, user_id, material, cantidad) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (com_id, user_id, material) DO UPDATE SET "
            "cantidad = inventario.cantidad + excluded.cantidad",
            [(str(com_id), user_id, m, c) for m, c in cosas.items()],
        )

    def _todo_o_nada(self, operacion) -> bool:
        """Hace la operación entera, o nada si falta algo por el camino."""
        try:
            with self._con:
                operacion()
        except _VentaImposible:
            return False
        return True

    def herramientas(self, com_id, user_id: str) -> set[str]:
        filas = self._con.execute(
            "SELECT herramienta FROM herramientas WHERE com_id = ? AND user_id = ?",
            (str(com_id), user_id),
        ).fetchall()
        return {f["herramienta"] for f in filas}

    def craftear(self, com_id, user_id: str, gasto: dict[str, int], da: dict[str, int] | None,
                 herramienta: str | None) -> bool:
        """Gasta los materiales y da lo crafteado. False si le falta algo."""

        def operacion():
            for material, cantidad in gasto.items():
                self._quitar_material(com_id, user_id, material, cantidad)
            if da:
                self._poner_materiales(com_id, user_id, da)
            if herramienta:
                self._con.execute(
                    "INSERT OR IGNORE INTO herramientas (com_id, user_id, herramienta) VALUES (?, ?, ?)",
                    (str(com_id), user_id, herramienta),
                )

        return self._todo_o_nada(operacion)

    def dar_esmeraldas(self, com_id, de_id: str, para_id: str, para_nick: str | None,
                       cantidad: int) -> bool:
        def operacion():
            self._quitar_esmeraldas(com_id, de_id, cantidad)
            self._sumar_esmeraldas(com_id, para_id, para_nick, cantidad)

        return self._todo_o_nada(operacion)

    def dar_material(self, com_id, de_id: str, para_id: str, material: str, cantidad: int) -> bool:
        def operacion():
            self._quitar_material(com_id, de_id, material, cantidad)
            self._poner_materiales(com_id, para_id, {material: cantidad})

        return self._todo_o_nada(operacion)

    #tienda

    def compras(self, com_id, user_id: str) -> set[str]:
        filas = self._con.execute(
            "SELECT articulo FROM compras WHERE com_id = ? AND user_id = ?", (str(com_id), user_id)
        ).fetchall()
        return {f["articulo"] for f in filas}

    def comprar(self, com_id, user_id: str, articulo: str, precio: int) -> bool:
        """False si no le llegan las esmeraldas."""

        def operacion():
            self._quitar_esmeraldas(com_id, user_id, precio)
            self._con.execute(
                "INSERT INTO compras (com_id, user_id, articulo) VALUES (?, ?, ?)",
                (str(com_id), user_id, articulo),
            )

        return self._todo_o_nada(operacion)

    def poner(self, com_id, user_id: str, columna: str, valor: str | None) -> None:
        """Pone (o quita, con None) el título o la mascota que se ve en el perfil."""
        #la columna no puede venir de fuera: solo estas
        if columna not in ("titulo", "mascota"):
            raise ValueError(f"columna no válida: {columna}")
        with self._con:
            self._con.execute(
                f"UPDATE usuarios SET {columna} = ? WHERE com_id = ? AND user_id = ?",
                (valor, str(com_id), user_id),
            )

    #mercado entre miembros

    def crear_oferta(self, com_id, user_id: str, nick: str | None, material: str, cantidad: int,
                     precio: int) -> Oferta | None:
        """Aparta los materiales del vendedor y los pone a la venta. None si no los tiene."""
        creada: list[int] = []

        def operacion():
            self._quitar_material(com_id, user_id, material, cantidad)
            cursor = self._con.execute(
                "INSERT INTO ofertas (com_id, vendedor_id, vendedor_nick, material, cantidad, precio, "
                "creada) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (str(com_id), user_id, nick, material, cantidad, precio, int(self._reloj())),
            )
            creada.append(cursor.lastrowid)

        if not self._todo_o_nada(operacion):
            return None
        return self.oferta(com_id, creada[0])

    def oferta(self, com_id, oferta_id: int) -> Oferta | None:
        fila = self._con.execute(
            "SELECT * FROM ofertas WHERE com_id = ? AND id = ?", (str(com_id), oferta_id)
        ).fetchone()
        return Oferta(**dict(fila)) if fila else None

    def ofertas(self, com_id) -> list[Oferta]:
        filas = self._con.execute(
            "SELECT * FROM ofertas WHERE com_id = ? ORDER BY id", (str(com_id),)
        ).fetchall()
        return [Oferta(**dict(f)) for f in filas]

    def comprar_oferta(self, com_id, oferta_id: int, comprador_id: str) -> bool:
        """Paga al vendedor y da los materiales al comprador. False si no le llega o ya no está."""
        oferta = self.oferta(com_id, oferta_id)
        if oferta is None:
            return False

        def operacion():
            cursor = self._con.execute("DELETE FROM ofertas WHERE id = ?", (oferta_id,))
            if cursor.rowcount != 1:
                raise _VentaImposible
            self._quitar_esmeraldas(com_id, comprador_id, oferta.precio)
            self._sumar_esmeraldas(com_id, oferta.vendedor_id, oferta.vendedor_nick, oferta.precio)
            self._poner_materiales(com_id, comprador_id, {oferta.material: oferta.cantidad})

        return self._todo_o_nada(operacion)

    def quitar_oferta(self, com_id, oferta_id: int, user_id: str) -> Oferta | None:
        """El vendedor la retira y recupera sus materiales."""
        oferta = self.oferta(com_id, oferta_id)
        if oferta is None or oferta.vendedor_id != user_id:
            return None
        with self._con:
            self._con.execute("DELETE FROM ofertas WHERE id = ?", (oferta_id,))
            self._poner_materiales(com_id, user_id, {oferta.material: oferta.cantidad})
        return oferta

    #misiones del día

    def avanzar_mision(self, com_id, user_id: str, nick: str | None, dia: str, clave: str,
                       cantidad: int, meta: int, premio: int) -> bool:
        """Suma progreso a una misión. True si con esto se completa (y se paga el premio)."""
        with self._con:
            self._con.execute(
                "INSERT INTO misiones (com_id, user_id, dia, clave, progreso) VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT (com_id, user_id, dia, clave) DO UPDATE SET "
                "progreso = misiones.progreso + excluded.progreso",
                (str(com_id), user_id, dia, clave, cantidad),
            )
            cursor = self._con.execute(
                "UPDATE misiones SET cobrada = 1 WHERE com_id = ? AND user_id = ? AND dia = ? "
                "AND clave = ? AND cobrada = 0 AND progreso >= ?",
                (str(com_id), user_id, dia, clave, meta),
            )
            if cursor.rowcount != 1:
                return False
            self._sumar_esmeraldas(com_id, user_id, nick, premio)
        return True

    def progreso_misiones(self, com_id, user_id: str, dia: str) -> dict[str, tuple[int, bool]]:
        filas = self._con.execute(
            "SELECT clave, progreso, cobrada FROM misiones WHERE com_id = ? AND user_id = ? AND dia = ?",
            (str(com_id), user_id, dia),
        ).fetchall()
        return {f["clave"]: (f["progreso"], bool(f["cobrada"])) for f in filas}

    def espera(self, com_id, user_id: str, accion: str) -> int:
        """Hasta cuándo tiene que esperar para volver a hacer esa acción (0 si puede ya)."""
        fila = self._con.execute(
            "SELECT hasta FROM esperas WHERE com_id = ? AND user_id = ? AND accion = ?",
            (str(com_id), user_id, accion),
        ).fetchone()
        return fila["hasta"] if fila else 0

    def poner_espera(self, com_id, user_id: str, accion: str, hasta: int) -> None:
        with self._con:
            self._con.execute(
                "INSERT INTO esperas (com_id, user_id, accion, hasta) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (com_id, user_id, accion) DO UPDATE SET hasta = excluded.hasta",
                (str(com_id), user_id, accion, hasta),
            )

    def cobrar_diario(self, com_id, user_id: str, nickname: str | None, hoy: str, ayer: str,
                      cuanto) -> tuple[int, int] | None:
        """Cobra el !diario. Devuelve (racha, esmeraldas), o None si ya lo cobró hoy.

        cuanto(racha) dice cuántas esmeraldas da esa racha.
        """
        with self._con:
            fila = self._con.execute(
                "SELECT ultimo, racha FROM diario WHERE com_id = ? AND user_id = ?",
                (str(com_id), user_id),
            ).fetchone()
            if fila and fila["ultimo"] == hoy:
                return None
            racha = fila["racha"] + 1 if fila and fila["ultimo"] == ayer else 1
            self._con.execute(
                "INSERT INTO diario (com_id, user_id, ultimo, racha) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (com_id, user_id) DO UPDATE SET ultimo = excluded.ultimo, "
                "racha = excluded.racha",
                (str(com_id), user_id, hoy, racha),
            )
            esmeraldas = cuanto(racha)
            self._sumar_esmeraldas(com_id, user_id, nickname, esmeraldas)
        return racha, esmeraldas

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

    def contar_usuarios(self, com_id) -> int:
        fila = self._con.execute(
            "SELECT COUNT(*) FROM usuarios WHERE com_id = ?", (str(com_id),)
        ).fetchone()
        return fila[0]
