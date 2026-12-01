"""Pruebas de las expediciones (!expedicion y !elegir)."""

import random
import unittest

from bot import comandos, textos
from bot.funciones.coleccion import coleccion
from bot.funciones.economia import reglas_economia
from bot.funciones.expediciones import expediciones
from bot.funciones.expediciones.expediciones import EnCurso, NoPuede
from bot.nucleo.db import BaseDeDatos


class AzarFijo(random.Random):
    """choices() siempre elige el resultado de ese índice; el resto, con semilla."""

    def __init__(self, indice: int):
        super().__init__(3)
        self.indice = indice

    def choices(self, poblacion, weights=None, k=1):
        return [poblacion[min(self.indice, len(poblacion) - 1)]]


class TestExpediciones(unittest.TestCase):
    def setUp(self):
        self.ahora = [1_000_000]
        self.db = BaseDeDatos(reloj=lambda: self.ahora[0])
        self.addCleanup(self.db.cerrar)
        self.mina = expediciones.zonas()["mina"]

    def c(self, texto):
        ctx = comandos.Contexto(args=[], autor_id="uid-steve", autor_nick="Steve", com_id="123", db=self.db)
        return comandos.responder(texto, ctx)

    def test_contenido_bien_escrito(self):
        for zona in expediciones.zonas().values():
            self.assertGreaterEqual(len(zona.encuentros), expediciones.ENCUENTROS, zona.clave)
            self.assertTrue(zona.requisito is None or zona.requisito in reglas_economia.HERRAMIENTAS)
            for encuentro in zona.encuentros:
                self.assertTrue(1 <= len(encuentro["opciones"]) <= len(expediciones.LETRAS))
                for opcion in encuentro["opciones"]:
                    for resultado in opcion["resultados"]:
                        premio = resultado["premio"]
                        self.assertGreater(resultado["peso"], 0)
                        if "material" in premio:
                            self.assertIn(premio["material"], reglas_economia.MATERIALES)
                            self.assertLessEqual(premio["min"], premio["max"])
                        if "mob" in premio:
                            self.assertTrue(any(m.lugar == premio["mob"] for m in coleccion.catalogo().values()))

    def test_requisitos_y_espera(self):
        nether = expediciones.zonas()["nether"]
        no = expediciones.empezar(self.db, "123", "uid-steve", nether, set())
        self.assertEqual(no, NoPuede("requisito", requisito="espada_hierro"))
        self.assertIsInstance(expediciones.empezar(self.db, "123", "uid-steve", self.mina, set()), EnCurso)
        self.assertEqual(expediciones.empezar(self.db, "123", "uid-steve", self.mina, set()), NoPuede("en_curso"))

    def test_expedicion_completa_entrega_todo(self):
        expediciones.empezar(self.db, "123", "uid-steve", self.mina, set(), random.Random(1))
        total = expediciones.Botin()
        for _ in range(expediciones.ENCUENTROS):
            #la opción b y su primer resultado; si es una huida, la expedición acaba antes
            resultado = expediciones.elegir(self.db, "123", "uid-steve", "Steve", "b", AzarFijo(0))
            total.esmeraldas += resultado.esmeraldas
            for m, c in resultado.materiales.items():
                total.materiales[m] = total.materiales.get(m, 0) + c
            if resultado.terminada:
                break
        self.assertTrue(resultado.terminada)
        self.assertIsNone(expediciones.actual(self.db, "123", "uid-steve"))
        esperado = total.mitad() if resultado.huida else total
        self.assertEqual(self.db.esmeraldas("123", "uid-steve"), esperado.esmeraldas)
        self.assertEqual(self.db.inventario("123", "uid-steve"), esperado.materiales)

    def test_huir_deja_la_mitad(self):
        botin = expediciones.Botin(45, {"hierro": 5, "oro": 1})
        self.assertEqual(botin.mitad(), expediciones.Botin(22, {"hierro": 2}))

    def test_comandos(self):
        self.assertIn("!expedicion mina", self.c("!expedicion"))
        self.assertEqual(self.c("!expedicion nether"),
                         textos.EXPEDICION_REQUISITO.format(zona="el Nether", herramienta="Espada de hierro"))
        self.assertEqual(self.c("!elegir a"), textos.EXPEDICION_NINGUNA)
        self.assertEqual(self.c("!expedicion luna"), textos.EXPEDICION_FORMATO)
        salida = self.c("!expedicion mina")
        self.assertIn("Encuentro 1 de 3", salida)
        self.assertIn("Encuentro 1 de 3", self.c("!expedicion"))
        self.assertEqual(self.c("!elegir z"), textos.ELEGIR_FORMATO)
        self.assertEqual(self.c("!expedicion mina"), textos.EXPEDICION_EN_CURSO)
        #al acabarla (bien o huyendo), no se puede volver a la mina hasta que pase la espera
        while expediciones.actual(self.db, "123", "uid-steve") is not None:
            self.c("!elegir a")
        self.assertTrue(self.c("!expedicion mina").startswith("Aún estás recuperándote de tu viaje por la mina"))


if __name__ == "__main__":
    unittest.main()
