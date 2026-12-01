"""Pruebas: BaseDeDatos."""

import os
import tempfile
import unittest

from bot.nucleo.db import BaseDeDatos
from tests.ayudantes import (
    nueva_db,
    tearDownModule,  # noqa: F401
)


class TestBaseDeDatos(unittest.TestCase):
    def test_cuenta_mensajes_y_guarda_el_ultimo_nick(self):
        ahora = [1000]
        db = nueva_db(reloj=lambda: ahora[0])
        db.registrar_mensaje("123", "uid-1", "Steve")
        ahora[0] = 2000
        db.registrar_mensaje("123", "uid-1", "SteveMinero")
        usuario = db.usuario("123", "uid-1")
        self.assertEqual(usuario.mensajes, 2)
        self.assertEqual(usuario.nickname, "SteveMinero")
        self.assertEqual(usuario.primera_vez, 1000)
        self.assertEqual(usuario.ultimo_mensaje, 2000)

    def test_cada_comunidad_por_separado(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-1", "Steve")
        db.registrar_mensaje(456, "uid-1", "Steve")
        self.assertEqual(db.contar_usuarios("123"), 1)
        self.assertEqual(db.contar_usuarios("456"), 1)
        self.assertIsNone(db.usuario("789", "uid-1"))

    def test_actualizar_nivel_devuelve_el_anterior(self):
        db = nueva_db()
        db.registrar_mensaje("123", "uid-1", "Steve")
        self.assertIsNone(db.actualizar_nivel("123", "uid-1", 4))
        self.assertEqual(db.actualizar_nivel("123", "uid-1", 5), 4)
        self.assertEqual(db.usuario("123", "uid-1").nivel, 5)

    def test_una_base_de_datos_vieja_se_actualiza_sola(self):
        import sqlite3

        from bot.nucleo import db as modulo_db
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "vieja.db")
            #creo una base de datos como la de la versión anterior, sin la columna nivel
            con = sqlite3.connect(ruta)
            con.executescript(modulo_db.MIGRACIONES[0])
            con.execute("PRAGMA user_version = 1")
            con.execute("INSERT INTO usuarios VALUES ('123', 'uid-1', 'Steve', 1, 1, 9)")
            con.commit()
            con.close()
            db = BaseDeDatos(ruta)
            self.assertEqual(db.usuario("123", "uid-1").mensajes, 9)
            self.assertIsNone(db.usuario("123", "uid-1").nivel)
            db.cerrar()

    def test_los_datos_sobreviven_a_un_reinicio(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "sub", "bot.nucleo.db")
            db = BaseDeDatos(ruta)
            db.registrar_mensaje("123", "uid-1", "Steve")
            db.cerrar()
            db = BaseDeDatos(ruta)
            self.assertEqual(db.usuario("123", "uid-1").mensajes, 1)
            db.cerrar()


if __name__ == "__main__":
    unittest.main()
