"""Pruebas de los jefes comunitarios: aparecer, atacar, contraataques, premios y anuncios."""

import asyncio
import random
import unittest
import unittest.mock as mock

from bot import comandos, textos
from bot.dibujo import escenas
from bot.funciones.coleccion import coleccion
from bot.funciones.comunidad import logros
from bot.funciones.economia import reglas_economia
from bot.funciones.jefes import jefes
from bot.funciones.jefes.jefes import Aparicion, Cansado, Golpe, Huida, Resumen
from bot.funciones.perfil import apariencia
from bot.nucleo.db import BaseDeDatos

CHAT = "chat-jefes"


async def sin_fotos(enlaces):
    return [None] * len(enlaces)


class AzarFijo(random.Random):
    """Un azar que siempre saca lo mismo en random() (el resto, normal con semilla)."""

    def __init__(self, valor: float):
        super().__init__(1)
        self.valor = valor

    def random(self):
        return self.valor


class Base(unittest.TestCase):
    def setUp(self):
        self.ahora = [1_000_000]
        self.db = BaseDeDatos(reloj=lambda: self.ahora[0])
        self.addCleanup(self.db.cerrar)
        self.actividad = jefes.Actividad(reloj=lambda: self.ahora[0])
        self.catalogo = jefes.catalogo()

    def esperar(self, segundos):
        self.ahora[0] += segundos

    def combate(self, clave="devastador", personas=3):
        return jefes.aparecer(self.db, "123", CHAT, personas, self.catalogo[clave])

    def atacar(self, combate, user="uid-steve", nick="Steve", herramientas=frozenset(), azar=None):
        return jefes.atacar(self.db, combate, user, nick, set(herramientas), azar or random.Random(1))

    def dejar_vida(self, combate, vida):
        self.db.ejecutar("UPDATE jefes SET vida = ? WHERE id = ?", (vida, combate.id))

    def c(self, texto, autor="uid-steve", nick="Steve", **datos):
        ctx = comandos.Contexto(args=[], autor_id=autor, autor_nick=nick, com_id="123", db=self.db, chat_id=CHAT,
                                actividad=self.actividad, **datos)
        with mock.patch("bot.amino.fotos.descargar_varias", sin_fotos):
            respuesta = comandos.responder(texto, ctx)
            return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta


class TestCatalogo(unittest.TestCase):
    def test_bien_escrito(self):
        todos = jefes.catalogo()
        #los cinco de Minecraft y los de los demás temas
        self.assertEqual(len(jefes.de_tema("minecraft")), 5)
        self.assertEqual(len(todos), sum(len(jefes.de_tema(t)) for t in ("minecraft", "sonic")))
        for jefe in todos.values():
            self.assertTrue(jefe.lugar == "llanura" or jefe.lugar in escenas.ESCENAS, jefe.clave)
            rejilla, colores = jefe.icono
            self.assertEqual((len(rejilla), {len(f) for f in rejilla}), (8, {8}), jefe.clave)
            self.assertLessEqual(set("".join(rejilla)) - {"."}, set(colores), jefe.clave)
            self.assertGreater(jefe.vida, 0)
            self.assertGreater(jefe.peso, 0)

    def test_buscar(self):
        self.assertEqual(jefes.buscar("dragón").clave, "dragon")
        self.assertEqual(jefes.buscar("Dragón del End").clave, "dragon")
        self.assertEqual(jefes.buscar("guardián").clave, "guardian_anciano")
        self.assertEqual(jefes.buscar("WITHER").clave, "wither")
        self.assertIsNone(jefes.buscar("herobrine"))

    def test_cada_arma_se_craftea(self):
        for arma in jefes.ARMAS:
            if arma is not None:
                self.assertEqual(reglas_economia.RECETAS[arma].herramienta, arma)
                self.assertEqual(reglas_economia.HERRAMIENTAS[arma].accion, "atacar")
        self.assertEqual(jefes.arma({"espada_piedra", "espada_diamante", "escudo"}), "espada_diamante")
        self.assertIsNone(jefes.arma({"escudo", "pico_hierro"}))

    def test_repartir(self):
        self.assertEqual(jefes.repartir({"a": 300, "b": 100}, 400), {"a": 300, "b": 100})
        #nadie se va con menos del mínimo
        self.assertEqual(jefes.repartir({"a": 990, "b": 10}, 100, minimo=20), {"a": 99, "b": 20})

    def test_el_dragon_ya_no_se_vende(self):
        self.assertTrue(reglas_economia.TIENDA["dragon"].exclusivo)


class TestCombate(Base):
    def test_la_vida_crece_con_la_gente(self):
        jefe = self.catalogo["wither"]
        self.assertEqual(self.combate("wither", personas=1).vida, jefe.vida * jefes.MIN_ACTIVOS)
        self.db.ejecutar("UPDATE jefes SET estado = 'escapado'")
        self.assertEqual(self.combate("wither", personas=10).vida, jefe.vida * 10)

    def test_atacar_y_esperar(self):
        combate = self.combate()
        golpe = self.atacar(combate)
        self.assertIsInstance(golpe, Golpe)
        self.assertGreaterEqual(golpe.dano, jefes.ARMAS[None][0])
        self.assertEqual(golpe.vida, combate.vida - golpe.dano)
        cansado = self.atacar(combate)
        self.assertEqual(cansado, Cansado(jefes.ESPERA_ATAQUE, aturdido=False))
        self.esperar(jefes.ESPERA_ATAQUE)
        self.assertIsInstance(self.atacar(combate), Golpe)

    def test_las_espadas_pegan_mas(self):
        combate = self.combate("dragon", personas=20)
        for i in range(30):
            golpe = self.atacar(combate, user=f"uid-{i}", herramientas={"espada_diamante"}, azar=AzarFijo(0.5))
            self.assertTrue(jefes.ARMAS["espada_diamante"][0] <= golpe.dano <= jefes.ARMAS["espada_diamante"][1])
        critico = self.atacar(combate, user="uid-x", azar=AzarFijo(0.0))
        self.assertTrue(critico.critico)
        self.assertEqual(critico.dano % 2, 0)

    def test_victoria_y_premios(self):
        combate = self.combate()
        self.atacar(combate, "uid-alex", "Alex")
        self.dejar_vida(combate, 1)
        golpe = self.atacar(combate, "uid-steve", "Steve")
        victoria = golpe.victoria
        self.assertIsNotNone(victoria)
        self.assertEqual(golpe.vida, 0)
        self.assertIsNone(jefes.activo(self.db, "123", CHAT))
        premios = {p.user_id: p for p in victoria.premios}
        self.assertEqual(victoria.golpe_final, "uid-steve")
        #cada uno cobra lo suyo, y los extras van a quien toca
        for premio in victoria.premios:
            self.assertEqual(self.db.esmeraldas("123", premio.user_id), premio.esmeraldas)
            self.assertGreaterEqual(premio.esmeraldas, jefes.PREMIO_MINIMO)
        self.assertGreaterEqual(premios[victoria.mejor].esmeraldas, jefes.EXTRA_MEJOR)
        #quien más daño hizo encuentra un mob épico o legendario
        self.assertIn(victoria.mob.mob.rareza, ("epico", "legendario"))
        self.assertIn(victoria.mob.mob.clave, coleccion.de(self.db, "123", victoria.mejor))
        #ya no se le puede pegar
        self.assertEqual(self.atacar(combate, "uid-bob", "Bob"), Cansado(0, aturdido=False))

    def test_el_dragon_da_titulo_y_marco(self):
        combate = self.combate("dragon")
        self.atacar(combate, "uid-alex", "Alex")
        self.dejar_vida(combate, 1)
        self.atacar(combate, "uid-steve", "Steve")
        for user in ("uid-alex", "uid-steve"):
            self.assertTrue(apariencia.tiene(self.db, "123", user, "dragon"))
            self.assertTrue(apariencia.tiene(self.db, "123", user, "marco_dragon"))
            nuevos = [lg.clave for lg in logros.revisar(self.db, "123", user)]
            self.assertIn("cazajefes", nuevos)
            self.assertIn("matadragones", nuevos)


class TestVigilante(Base):
    def revisar(self, azar=None):
        return jefes.revisar(self.db, self.actividad, 15, azar or AzarFijo(0.99))

    def test_resumen_de_golpes(self):
        combate = self.combate()
        self.atacar(combate, "uid-steve", "Steve")
        self.atacar(combate, "uid-alex", "Alex")
        sucesos = self.revisar()
        self.assertEqual(len(sucesos), 1)
        self.assertIsInstance(sucesos[0], Resumen)
        self.assertEqual([g.nickname for g in sucesos[0].golpes], ["Steve", "Alex"])
        #los golpes se cuentan una sola vez
        self.assertEqual(self.revisar(), [])

    def test_contraataque(self):
        combate = self.combate()
        self.atacar(combate, "uid-steve", "Steve")
        self.revisar()
        self.esperar(jefes.CADA_CONTRAATAQUE)
        sucesos = self.revisar(AzarFijo(0.99))
        self.assertEqual(sucesos[0].contraataque.aturdidos, ["Steve"])
        cansado = self.atacar(combate, "uid-steve", "Steve")
        self.assertTrue(cansado.aturdido)

    def test_el_escudo_para(self):
        combate = self.combate()
        self.db.craftear("123", "uid-steve", {}, None, "escudo")
        self.atacar(combate, "uid-steve", "Steve")
        self.revisar()
        self.esperar(jefes.CADA_CONTRAATAQUE)
        contraataque = self.revisar(AzarFijo(0.1))[0].contraataque
        self.assertEqual((contraataque.aturdidos, contraataque.parados), ([], ["Steve"]))

    def test_se_escapa(self):
        combate = self.combate()
        self.atacar(combate, "uid-steve", "Steve")
        self.esperar(jefes.DURACION)
        sucesos = self.revisar()
        self.assertIsInstance(sucesos[0], Huida)
        self.assertEqual(len(sucesos[0].luchadores), 1)
        self.assertIsNone(jefes.activo(self.db, "123", CHAT))

    def test_aparece_solo_con_ambiente(self):
        jefes.poner_chat(self.db, "123", CHAT)
        siempre = AzarFijo(0.0)
        #sin nadie escribiendo, no aparece
        self.assertEqual(self.revisar(siempre), [])
        self.actividad.registrar(CHAT, "uid-steve")
        self.assertEqual(self.revisar(siempre), [])
        self.actividad.registrar(CHAT, "uid-alex")
        sucesos = self.revisar(siempre)
        self.assertIsInstance(sucesos[0], Aparicion)
        #con uno en marcha no sale otro, ni justo después de irse
        self.assertEqual([s for s in self.revisar(siempre) if isinstance(s, Aparicion)], [])
        self.esperar(jefes.DURACION)
        self.revisar(siempre)
        self.actividad.registrar(CHAT, "uid-steve")
        self.actividad.registrar(CHAT, "uid-alex")
        self.assertEqual([s for s in self.revisar(siempre) if isinstance(s, Aparicion)], [])

    def test_como_mucho_al_dia(self):
        jefes.poner_chat(self.db, "123", CHAT)
        apariciones = 0
        for _ in range(12):
            self.actividad.registrar(CHAT, "uid-steve")
            self.actividad.registrar(CHAT, "uid-alex")
            apariciones += sum(isinstance(s, Aparicion) for s in self.revisar(AzarFijo(0.0)))
            self.esperar(2 * 3600)
        #en 22 horas con el chat siempre animado: justo MAX_AL_DIA
        self.assertEqual(apariciones, jefes.MAX_AL_DIA)


class TestComandos(Base):
    def test_elegir_chat(self):
        self.assertEqual(self.c("!jefe"), textos.JEFE_SIN_CHAT)
        self.assertEqual(self.c("!jefe aquí"), textos.SOLO_STAFF)
        self.assertEqual(self.c("!jefe aquí", es_staff=True), textos.JEFES_AQUI.format(maximo=jefes.MAX_AL_DIA))
        self.assertEqual(jefes.chat(self.db, "123"), CHAT)
        self.assertEqual(self.c("!jefe"), textos.JEFE_NINGUNO)
        self.assertEqual(self.c("!jefe no", es_staff=True), textos.JEFES_QUITADO)

    def test_invocar_y_atacar(self):
        self.assertEqual(self.c("!atacar"), textos.ATACAR_NADA)
        self.assertEqual(self.c("!jefe invocar herobrine", es_staff=True)[:24], textos.JEFE_NO_EXISTE[:24])
        aparece = self.c("!jefe invocar dragón", es_staff=True)
        self.assertIn("Dragón del End", aparece.texto)
        self.assertEqual(self.c("!jefe invocar", es_staff=True), textos.JEFE_YA_HAY)
        #un golpe normal no se contesta (se cuenta luego, todos juntos)
        self.assertIsNone(self.c("!atacar"))
        self.assertTrue(self.c("!atacar").startswith("Recupera el aliento"))
        estado = self.c("!jefe")
        self.assertIn("Steve —", estado)
        self.assertIn("▰", estado)

    def test_victoria_por_comando(self):
        self.c("!jefe invocar devastador", es_staff=True)
        combate = jefes.activo(self.db, "123", CHAT)
        self.c("!atacar", autor="uid-alex", nick="Alex")
        self.dejar_vida(combate, 1)
        victoria = self.c("!atacar")
        self.assertIsInstance(victoria, comandos.Respuesta)
        self.assertIn("¡Devastador vencido!", victoria.texto)
        self.assertEqual(set(victoria.menciones), {"uid-steve", "uid-alex"})
        con_tarjeta = self.c("!jefe invocar", es_staff=True, tarjetas=True)
        self.assertIsNotNone(con_tarjeta.imagen)

    def test_anuncios(self):
        combate = self.combate("wither")
        self.atacar(combate, "uid-steve", "Steve", azar=AzarFijo(0.0))
        resumen, = jefes.revisar(self.db, self.actividad, 15, AzarFijo(0.99))
        texto = asyncio.run(comandos.jefes.anuncio(resumen, None, False, self.db.ahora()))
        self.assertIn("(¡crítico!)", texto)
        self.assertIn("Wither ▰", texto)
        self.esperar(jefes.DURACION)
        huida, = jefes.revisar(self.db, self.actividad, 15)
        self.assertIn("lo intentaron", asyncio.run(comandos.jefes.anuncio(huida, None, False, self.db.ahora())))

    def test_top(self):
        combate = self.combate()
        self.atacar(combate, "uid-alex", "Alex")
        self.dejar_vida(combate, 1)
        self.atacar(combate, "uid-steve", "Steve")
        self.db.registrar_mensaje("123", "uid-steve", "Steve")
        texto = self.c("!top jefes")
        self.assertIn("1 jefes vencidos", texto)
        self.assertEqual(self.c("!top-jefes"), texto)


if __name__ == "__main__":
    unittest.main()
