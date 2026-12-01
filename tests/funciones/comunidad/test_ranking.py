"""Pruebas: Top."""

import unittest

from bot import textos
from bot.funciones.comunidad import ranking
from tests.ayudantes import (
    SubClientRanking,
    nueva_db,
    tearDownModule,  # noqa: F401
    top,
)


class TestTop(unittest.TestCase):
    def setUp(self):
        ranking.olvidar()

    def test_ranking_nativo_de_reputacion(self):
        sub = SubClientRanking([
            {"nickname": "Annn", "reputation": 11.98, "level": 3},
            {"nickname": None, "reputation": 5.68, "level": 2},
        ])
        respuesta = top("!top", sub_client=sub)
        self.assertIn("rankingType=3", sub.rutas[0])
        self.assertIn("[B]◆ 1. Annn — 12 de reputación · nivel 3", respuesta)
        #sin nick sale el nombre por defecto
        self.assertIn("2. " + textos.NOMBRE_POR_DEFECTO + " — 6 de reputación", respuesta)

    def test_ranking_nativo_del_dia_y_de_la_semana(self):
        casos = (("!top dia", 1), ("!top día", 1), ("!top hoy", 1), ("!top semana", 2),
                 ("!top SEMANA", 2), ("!top-actividad", 2), ("!top-dia", 1), ("!top-rep", 3),
                 ("!top-check", 4), ("!top-quiz", 5))
        for palabra, tipo in casos:
            #sin la memoria de un minuto, para que cada caso pregunte de verdad
            ranking.olvidar()
            sub = SubClientRanking([{"nickname": "Alex", "reputation": 1, "level": 1}])
            top(palabra, sub_client=sub)
            self.assertIn(f"rankingType={tipo}", sub.rutas[0], palabra)

    def test_en_el_dia_y_la_semana_solo_sale_el_nivel(self):
        sub = SubClientRanking([{"nickname": "Alex", "reputation": 50, "level": 4}])
        respuesta = top("!top semana", sub_client=sub)
        self.assertIn("1. Alex — nivel 4", respuesta)
        self.assertNotIn("reputación ·", respuesta)

    def test_nicks_con_saltos_de_linea_o_muy_largos(self):
        sub = SubClientRanking([
            {"nickname": "\nᰨ  🖤\n  Chubi  ", "reputation": 6, "level": 2},
            {"nickname": "x" * 80, "reputation": 1, "level": 1},
        ])
        respuesta = top("!top", sub_client=sub)
        self.assertIn("[B]◆ 1. ᰨ 🖤 Chubi — 6 de reputación", respuesta)
        self.assertIn("x" * 30 + "…", respuesta)
        self.assertNotIn("x" * 31, respuesta)

    def test_ranking_de_check_in(self):
        sub = SubClientRanking([{"nickname": "caro", "reputation": 5, "level": 2,
                                 "consecutiveCheckInDays": 12}])
        self.assertIn("caro — 12 días seguidos · nivel 2", top("!top-check", sub_client=sub))

    def test_ranking_de_quizzes_vacio(self):
        self.assertEqual(top("!top-quiz", sub_client=SubClientRanking([])), textos.TOP_VACIO)

    def test_el_ranking_se_recuerda_un_minuto(self):
        sub = SubClientRanking([{"nickname": "Alex", "reputation": 1, "level": 1}])
        top("!top-rep", sub_client=sub)
        top("!top", sub_client=sub)
        self.assertEqual(len(sub.rutas), 1)

    def test_si_altamino_falla(self):
        self.assertEqual(top("!top", sub_client=SubClientRanking(falla=True)), textos.TOP_ERROR)

    def test_ranking_de_trivia_y_mensajes(self):
        db = nueva_db()
        for _ in range(3):
            db.registrar_mensaje("123", "uid-alex", "Alex")
        db.registrar_mensaje("123", "uid-steve", "Steve")
        db.sumar_acierto_trivia("123", "uid-steve", "Steve")
        mensajes = top("!top mensajes", db=db)
        self.assertLess(mensajes.index("Alex — 3 mensajes"), mensajes.index("Steve — 1 mensajes"))
        trivia = top("!top trivia", db=db)
        self.assertIn("1. Steve — 1 aciertos", trivia)
        #quien no tiene aciertos no aparece
        self.assertNotIn("Alex", trivia)

    def test_ranking_vacio(self):
        self.assertEqual(top("!top trivia"), textos.TOP_VACIO)

    def test_tipo_desconocido(self):
        self.assertEqual(top("!top patatas"), textos.TOP_AYUDA)

    def test_solo_los_tres_primeros_en_negrita(self):
        db = nueva_db()
        for i in range(5):
            for _ in range(5 - i):
                db.registrar_mensaje("123", f"uid-{i}", f"Jugador{i}")
        respuesta = top("!top mensajes", db=db)
        self.assertIn("[B]◆ 3. Jugador2", respuesta)
        self.assertIn("\n◆ 4. Jugador3", respuesta)

    def test_la_columna_de_la_base_de_datos_no_viene_de_fuera(self):
        with self.assertRaises(ValueError):
            nueva_db().mejores("123", "nickname; DROP TABLE usuarios", 10)


if __name__ == "__main__":
    unittest.main()
