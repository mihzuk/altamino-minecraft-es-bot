"""La conexión con SQLite, las migraciones y las consultas genéricas."""

import os
import sqlite3
import time
from contextlib import contextmanager

from bot.nucleo.db.migraciones import MIGRACIONES


class Conexion:
    """Abre la base de datos, la pone al día y ofrece consultas genéricas."""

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
    #(como bot/funciones/eventos/agenda.py) en vez de hacer crecer este archivo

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

    @contextmanager
    def transaccion(self):
        """Varias escrituras juntas: se guardan todas al final, o ninguna si algo falla.

        Dentro hay que escribir con la conexión que da (no con ejecutar, que guarda al momento):
            with db.transaccion() as con:
                con.execute(...)
        """
        with self._con:
            yield self._con

    def copiar_a(self, ruta: str) -> None:
        """Copia la base de datos entera a otro archivo, aunque se esté usando (copia en caliente)."""
        destino = sqlite3.connect(ruta)
        try:
            with destino:
                self._con.backup(destino)
        finally:
            destino.close()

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
