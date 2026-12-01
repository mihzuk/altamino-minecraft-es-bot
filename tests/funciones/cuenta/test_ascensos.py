"""Pruebas de los ascensos: Bigotes acepta ser curador o líder, nunca agente."""

import unittest

from bot.funciones.cuenta import ascensos


class TestAscensos(unittest.TestCase):
    def test_acepta_curador_y_lider(self):
        self.assertEqual(ascensos.rango_aceptable({"type": 2, "title": "Curator invitation"}), "curador")
        self.assertEqual(ascensos.rango_aceptable({"type": 2, "title": "Leader invitation"}), "líder")
        self.assertEqual(ascensos.rango_aceptable({"type": 2, "title": "Invitación a líder"}), "líder")

    def test_nunca_agente_ni_lo_desconocido(self):
        for titulo in ("Agent invitation", "Agent transfer", "Transferir agente", "Owner invitation",
                       "Leader and agent invitation", "Host transfer", "Something else", ""):
            self.assertIsNone(ascensos.rango_aceptable({"type": 2, "title": titulo}), titulo)
        #otros tipos de aviso (avisos, sanciones) tampoco
        self.assertIsNone(ascensos.rango_aceptable({"type": 7, "title": "Curator invitation"}))


if __name__ == "__main__":
    unittest.main()
