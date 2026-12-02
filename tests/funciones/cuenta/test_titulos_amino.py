"""Pruebas de los títulos de verdad de AltAmino (cuando Bigotes sea staff)."""

import asyncio
import unittest
from datetime import date
from types import SimpleNamespace
import unittest.mock as mock

from bot.funciones.coleccion import coleccion
from bot.funciones.cuenta import titulos_amino
from bot.funciones.temporada import temporada
from bot.nucleo.db import BaseDeDatos


class SubClientFalso:
    def __init__(self, titulos=None, puede=True):
        self.titulos = {uid: list(t) for uid, t in (titulos or {}).items()}
        self.puede = puede
        self.ediciones = []

    async def get_user_info(self, user_id):
        return SimpleNamespace(extensions={"customTitles": self.titulos.get(user_id, [])})

    async def edit_titles(self, user_id, titulos):
        if not self.puede:
            return {"api:statuscode": 110, "api:message": "Sin permiso"}
        self.ediciones.append((user_id, titulos))
        self.titulos[user_id] = [{"title": t, "color": c} for d in titulos for t, c in d.items()]
        return {"api:statuscode": 0}


class TestTitulosAmino(unittest.TestCase):
    def setUp(self):
        self.db = BaseDeDatos()
        self.addCleanup(self.db.cerrar)

    def poner(self, sub):
        return asyncio.run(titulos_amino.poner_pendientes(self.db, lambda com_id: sub))

    def test_juntar_no_borra_los_que_habia(self):
        actuales = [{"title": "Líder de PvP", "color": "#FF0000"}]
        nueva = titulos_amino.juntar(actuales, "Vencedor del dragón", "#B05AF0")
        self.assertEqual(nueva, [{"title": "Líder de PvP", "color": "#FF0000"},
                                 {"title": "Vencedor del dragón", "color": "#B05AF0"}])
        self.assertIsNone(titulos_amino.juntar(nueva, "Vencedor del dragón", "#B05AF0"))

    def test_poner_los_pendientes(self):
        sub = SubClientFalso({"uid-1": [{"title": "Del staff", "color": "#000000"}]})
        titulos_amino.pedir(self.db, "123", "uid-1", titulos_amino.DRAGON)
        #pedirlo dos veces no lo duplica
        titulos_amino.pedir(self.db, "123", "uid-1", titulos_amino.DRAGON)
        self.assertEqual(self.poner(sub), 1)
        self.assertEqual([t["title"] for t in sub.titulos["uid-1"]], ["Del staff", "Vencedor del dragón"])
        self.assertEqual(titulos_amino.pendientes(self.db), [])

    def test_sin_permiso_se_quedan_esperando(self):
        titulos_amino.pedir(self.db, "123", "uid-1", titulos_amino.ARQUITECTO)
        self.assertEqual(self.poner(SubClientFalso(puede=False)), 0)
        self.assertEqual(len(titulos_amino.pendientes(self.db)), 1)
        #el día que Bigotes es staff, se ponen
        self.assertEqual(self.poner(SubClientFalso()), 1)

    def test_los_premios_los_piden(self):
        mobs = list(coleccion.catalogo().values())
        #la colección se completa en otro mes, para que sus puntos no cuenten en la temporada de diciembre
        with mock.patch("bot.nucleo.tiempo.hoy", lambda: date(2026, 11, 10)):
            for mob in mobs:
                coleccion.guardar(self.db, "123", "uid-1", mob, False)
        with mock.patch("bot.nucleo.tiempo.hoy", lambda: date(2026, 12, 10)):
            temporada.sumar(self.db, "123", "uid-2", "Bob", "jefe")
        with mock.patch("bot.nucleo.tiempo.hoy", lambda: date(2027, 1, 2)):
            temporada.cerrar_pendientes(self.db)
        pedidos = {(u, t) for _, u, t, _ in titulos_amino.pendientes(self.db, 50)}
        self.assertIn(("uid-1", "Coleccionista de mobs"), pedidos)
        self.assertIn(("uid-2", "Campeón de diciembre de 2026"), pedidos)


if __name__ == "__main__":
    unittest.main()
