"""Pruebas de !check-in (el check-in y la lotería de hoy, a mano) y de !aspecto (el color del
nombre, el efecto y la nota del perfil de Bigotes)."""

import asyncio
import unittest
import unittest.mock as mock
from datetime import date

from zarpa.utils import exceptions

from bot import comandos, textos
from bot.funciones.cuenta import checkin
from tests.ayudantes import SubClientRutas, contexto, nueva_db, tearDownModule  # noqa: F401

HOY = date(2026, 12, 4)
COSMETICOS = {"cosmetics": {"nameStyle": {"colors": ["#FF8A3D"]}, "profileEffect": None,
                            "effectCatalog": [{"effectId": "confetti", "label": "Confetti"},
                                              {"effectId": "nieve", "label": "Nieve"}]}}


def pedir(texto, sub_client, staff=True, db=None):
    ctx = contexto(db=db, es_staff=staff, sub_client=sub_client, chat_id="chat-1", texto=texto)
    respuesta = comandos.responder(texto, ctx)
    return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta


class TestCheckInAMano(unittest.TestCase):
    def setUp(self):
        parche = mock.patch("bot.nucleo.tiempo.hoy", lambda: HOY)
        parche.start()
        self.addCleanup(parche.stop)
        self.db = nueva_db()

    def test_solo_staff_y_sin_conexion(self):
        self.assertEqual(pedir("!check-in", SubClientRutas(), staff=False), textos.SOLO_STAFF)
        self.assertEqual(pedir("!check-in", None), textos.CHECKIN_SIN_CONEXION)

    def test_hace_el_check_in_y_la_loteria(self):
        sub = SubClientRutas({"/check-in": {"consecutiveCheckInDays": 3},
                              "/lottery": {"lotteryLog": {"awardValue": 5}}})
        texto = pedir("!check-in", sub, db=self.db)
        self.assertIn("3 días seguidos", texto)
        self.assertIn("me dio 5 monedas", texto)
        self.assertEqual(sub.rutas(), ["/x123/s/check-in", "/x123/s/check-in/lottery"])
        #el vigilante ya no lo repite hoy, y otro !check-in tampoco pide nada
        self.assertFalse(checkin.toca(self.db, "123"))
        otra = SubClientRutas()
        self.assertIn("Hoy ya hice el check-in y la lotería me dio 5 monedas", pedir("!check-in", otra, db=self.db))
        self.assertEqual(otra.peticiones, [])

    def test_loteria_sin_premio_o_sin_saber(self):
        sub = SubClientRutas({"/lottery": {"lotteryLog": {"awardValue": 0}}})
        self.assertIn("no me dio nada", pedir("!check-in", sub, db=self.db))
        self.assertIn("la lotería ya está jugada", pedir("!check-in", sub, db=self.db))
        self.assertIn("no dijo el premio", pedir("!check-in", SubClientRutas(), db=nueva_db()))

    def test_si_falla_el_check_in_se_puede_reintentar(self):
        texto = pedir("!check-in", SubClientRutas(fallos={"/check-in": ConnectionError("sin red.")}), db=self.db)
        self.assertIn("no me dejó hacer el check-in: sin red. Si ya", texto)
        self.assertEqual(checkin.estado_loteria_de_hoy(self.db, "123"), checkin.CHECKIN_FALLIDO)
        texto = pedir("!check-in", SubClientRutas({"/check-in": {"api:statuscode": 3102, "api:message": "ya"}}),
                      db=self.db)
        self.assertIn("check-in: ya", texto)
        self.assertIn("Check-in hecho.", pedir("!check-in", SubClientRutas(), db=self.db))

    def test_si_ya_estaba_hecho_desde_la_app(self):
        #el check-in ya estaba: se juega la lotería
        sub = SubClientRutas({"/lottery": {"lotteryLog": {"awardValue": 1}}},
                             fallos={"/check-in": exceptions.AlreadyCheckedIn("Sorry, you can't check in any more.")})
        self.assertIn("me dio 1 monedas", pedir("!check-in", sub, db=self.db))
        #y la lotería también: ya no queda nada que hacer hoy
        sub = SubClientRutas(fallos={"/check-in": exceptions.AlreadyCheckedIn(),
                                     "/lottery": exceptions.AlreadyPlayedLottery()})
        db = nueva_db()
        self.assertIn("la lotería ya está jugada", pedir("!check-in", sub, db=db))
        self.assertTrue(checkin.ya_hecho(db, "123"))

    def test_si_falla_la_loteria_solo_se_reintenta_ella(self):
        sub = SubClientRutas({"/check-in": {"consecutiveCheckInDays": 1}},
                             fallos={"/lottery": ConnectionError("caída")})
        texto = pedir("!check-in", sub, db=self.db)
        self.assertIn("El check-in está hecho (1 día seguido), pero la lotería falló: caída", texto)
        sub = SubClientRutas({"/lottery": {"api:statuscode": 105, "api:message": "otra vez no"}})
        self.assertIn("la lotería falló: otra vez no", pedir("!check-in", sub, db=self.db))
        self.assertEqual(sub.rutas(), ["/x123/s/check-in/lottery"])
        sub = SubClientRutas({"/lottery": {"lotteryLog": {"awardValue": 2}}})
        self.assertIn("me dio 2 monedas", pedir("!check-in", sub, db=self.db))
        self.assertEqual(sub.rutas(), ["/x123/s/check-in/lottery"])


class TestAspecto(unittest.TestCase):
    def test_solo_staff_y_sin_conexion(self):
        self.assertEqual(pedir("!aspecto", SubClientRutas(), staff=False), textos.SOLO_STAFF)
        self.assertEqual(pedir("!aspecto", None), textos.ASPECTO_SIN_CONEXION)

    def test_ver_el_aspecto(self):
        sub = SubClientRutas({"/cosmetics/me": COSMETICOS, "/profile-note": {"note": {"text": "De guardia"}}})
        texto = pedir("!aspecto", sub)
        self.assertIn("Color del nombre: #FF8A3D", texto)
        self.assertIn("Efecto del perfil: ninguno", texto)
        self.assertIn("Nota del perfil: De guardia", texto)
        self.assertIn("confetti, nieve", texto)
        sub = SubClientRutas({"/cosmetics/me": {"cosmetics": {"nameStyle": None}}})
        self.assertIn("Color del nombre: el normal", pedir("!aspecto", sub))

    def test_color(self):
        sub = SubClientRutas()
        self.assertIn("nombre de #FF8A3D → #3DA5FF", pedir("!aspecto color #ff8a3d #3DA5FF", sub))
        self.assertIn("color de siempre", pedir("!aspecto color quitar", sub))
        datos = [d for m, _, d in sub.peticiones if m == "POST"]
        self.assertEqual(datos, [{"nameStyle": {"colors": ["#FF8A3D", "#3DA5FF"]}}, {"nameStyle": None}])
        for mal in ("!aspecto color rojo", "!aspecto color #FFF", "!aspecto color #111111 #222222 #333333"):
            self.assertEqual(pedir(mal, sub), textos.ASPECTO_COLOR_MAL, mal)
        self.assertEqual(len(sub.peticiones), 2)

    def test_efecto(self):
        sub = SubClientRutas({"/cosmetics/me": COSMETICOS})
        self.assertIn("perfil con confetti", pedir("!aspecto efecto Confetti", sub))
        self.assertIn("sin efecto", pedir("!aspecto efecto quitar", sub))
        self.assertIn("confetti, nieve", pedir("!aspecto efecto fuegos", sub))
        datos = [d for m, _, d in sub.peticiones if m == "POST"]
        self.assertEqual(datos, [{"profileEffect": {"effectId": "confetti"}}, {"profileEffect": None}])
        self.assertIn("ninguno ahora mismo", pedir("!aspecto efecto fuegos", SubClientRutas()))

    def test_nota(self):
        sub = SubClientRutas()
        self.assertIn("nota nueva", pedir("!aspecto nota 4h ¡De Guardia!  hoy", sub))
        self.assertIn("nota nueva", pedir("!aspecto nota Siempre aquí", sub))
        self.assertIn("sin nota", pedir("!aspecto nota quitar", sub))
        self.assertEqual(pedir("!aspecto nota 4h", sub), textos.ASPECTO_FORMATO)
        notas = [d["note"] for _, _, d in sub.peticiones]
        self.assertEqual(notas, [{"text": "¡De Guardia!  hoy", "border": "none", "hours": 4},
                                 {"text": "Siempre aquí", "border": "none"}, None])

    def test_formato_y_errores(self):
        for mal in ("!aspecto bigotes", "!aspecto color", "!aspecto nota"):
            self.assertEqual(pedir(mal, SubClientRutas()), textos.ASPECTO_FORMATO, mal)
        sub = SubClientRutas(fallos={"/cosmetics/me": ValueError("solo AltAmino+")})
        self.assertIn("no me dejó cambiarlo: solo AltAmino+", pedir("!aspecto color #FF8A3D", sub))


if __name__ == "__main__":
    unittest.main()


class TestAnuncioYFondo(unittest.TestCase):
    def test_anuncio(self):
        chat = {"/chat/thread/chat-1": {"thread": {"extensions": {}}}}
        sub = SubClientRutas(chat)
        self.assertEqual(pedir("!anuncio Torneo el sábado a las 18:00", sub), textos.ANUNCIO_PUESTO)
        self.assertEqual(pedir("!anuncio quitar", sub), textos.ANUNCIO_QUITADO)
        cambios = [d for m, _, d in sub.peticiones if m == "POST"]
        self.assertEqual([(d["extensions"]["announcement"], d["extensions"]["pinAnnouncement"]) for d in cambios],
                         [("Torneo el sábado a las 18:00", True), (None, False)])
        self.assertEqual(pedir("!anuncio", sub), textos.ANUNCIO_FORMATO)
        self.assertEqual(pedir("!anuncio hola", SubClientRutas(), staff=False), textos.SOLO_STAFF)
        no_coa = SubClientRutas(chat, fallos={"/chat/thread/chat-1": PermissionError("You are not the host")})
        self.assertEqual(pedir("!anuncio hola", no_coa), textos.CHAT_SIN_PERMISO)
        self.assertEqual(pedir("!anuncio hola", SubClientRutas(fallos={"chat-1": ConnectionError("502")})),
                         textos.CHAT_ERROR)

    def test_fondo_del_chat(self):
        imagen = "https://media.altamino.top/user-uploads/images/x.jpg"

        def fondo(sub, respondido):
            ctx = contexto(es_staff=True, sub_client=sub, chat_id="chat-1", texto="!fondo-chat", respondido=respondido)
            respuesta = comandos.responder("!fondo-chat", ctx)
            return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta
        sub = SubClientRutas()
        self.assertEqual(fondo(sub, {"imagen": imagen}), textos.FONDO_CHAT_PUESTO)
        self.assertEqual(sub.peticiones[0][2]["media"], [100, imagen, None])
        self.assertEqual(fondo(sub, {"texto": "hola"}), textos.FONDO_CHAT_FORMATO)
        self.assertEqual(fondo(sub, None), textos.FONDO_CHAT_FORMATO)
        self.assertEqual(fondo(SubClientRutas(fallos={"/background": PermissionError("no access")}),
                               {"imagen": imagen}), textos.CHAT_SIN_PERMISO)
