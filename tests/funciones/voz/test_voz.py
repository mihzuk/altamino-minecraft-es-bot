"""Pruebas de la voz de Bigotes, sin el servicio de voces de verdad."""

import asyncio
import io
import math
import struct
import unittest
import wave
from unittest import mock

from bot import comandos, textos
from bot.funciones.voz import comandos as voz_comandos
from bot.funciones.voz import filtro, sintesis, voces
from bot.nucleo import tiempo
from bot.nucleo.ajustes import Ajustes
from tests.ayudantes import contexto, nueva_db, tearDownModule  # noqa: F401

AUDIO = b"\xff\xf1nota-de-voz"


def wav(segundos=0.5, frecuencia=22050) -> bytes:
    """Un pitido en WAV, para convertir sin red."""
    salida = io.BytesIO()
    with wave.open(salida, "wb") as archivo:
        archivo.setnchannels(1)
        archivo.setsampwidth(2)
        archivo.setframerate(frecuencia)
        muestras = (int(8000 * math.sin(2 * math.pi * 440 * n / frecuencia))
                    for n in range(int(segundos * frecuencia)))
        archivo.writeframes(b"".join(struct.pack("<h", m) for m in muestras))
    return salida.getvalue()


class TestFiltro(unittest.TestCase):
    def test_no_dice_groserias_aunque_vengan_disfrazadas(self):
        for texto in ("eres un idiota", "PUT4", "p u t a madre", "qué pendejooo", "Hijo de Puta", "IMBÉCIL"):
            with self.subTest(texto=texto):
                self.assertIsNotNone(filtro.que_no_dice(texto, []))

    def test_dice_las_palabras_normales_que_se_parecen(self):
        for texto in ("pero qué pera tan rica", "un cono de helado", "mi computadora", "disputa",
                      "hola a todos, soy Bigotes", "a b c"):
            with self.subTest(texto=texto):
                self.assertIsNone(filtro.que_no_dice(texto, []))

    def test_no_lee_enlaces_ni_las_palabras_prohibidas_de_la_comunidad(self):
        self.assertEqual(filtro.que_no_dice("entra a discord.gg/abc", []), "discord.gg")
        self.assertEqual(filtro.que_no_dice("me gusta el creeper", ["creeper"]), "creeper")


class TestVoces(unittest.TestCase):
    def test_busca_sin_tildes_ni_mayusculas(self):
        self.assertEqual(voces.buscar("Española"), "espanola")
        self.assertEqual(voces.buscar("ARDILLA"), "ardilla")
        self.assertIsNone(voces.buscar("hola"))
        self.assertIn(voces.POR_DEFECTO, voces.VOCES)

    def test_convierte_el_audio_en_nota_de_voz(self):
        aac = sintesis.a_aac(wav())
        #ADTS: cada trozo empieza por 0xFFF
        self.assertEqual(aac[0], 0xFF)
        self.assertEqual(aac[1] & 0xF0, 0xF0)
        self.assertGreater(len(aac), 500)

    def test_si_el_servicio_no_da_audio_falla(self):
        with mock.patch.object(sintesis, "_mp3", mock.AsyncMock(return_value=b"")), \
                self.assertRaises(RuntimeError):
            asyncio.run(sintesis.nota_de_voz("hola", voces.VOCES["bigotes"]))


class TestComandoVoz(unittest.TestCase):
    def setUp(self):
        voz_comandos.olvidar()
        self.db = nueva_db()
        self.addCleanup(self.db.cerrar)
        self.ajustes = Ajustes(self.db)
        self.ajustes.poner("voz", "si")
        self.ctx = contexto(self.db, com_id="123", autor_id="uid-1", ajustes=self.ajustes)
        self.sintetizar = mock.AsyncMock(return_value=AUDIO)
        parche = mock.patch.object(sintesis, "nota_de_voz", self.sintetizar)
        parche.start()
        self.addCleanup(parche.stop)

    def pedir(self, texto, autor_id="uid-1"):
        self.ctx.autor_id = autor_id
        respuesta = comandos.responder(texto, self.ctx)
        return asyncio.run(respuesta) if asyncio.iscoroutine(respuesta) else respuesta

    def test_dice_el_texto_con_la_voz_de_bigotes(self):
        respuesta = self.pedir("!voz hola a todos")

        self.assertEqual(respuesta.audio, AUDIO)
        self.assertEqual(respuesta.respaldo, textos.VOZ_RESPALDO.format(texto="hola a todos"))
        self.sintetizar.assert_awaited_once_with("hola a todos", voces.VOCES["bigotes"])

    def test_elige_otra_voz(self):
        self.pedir("!voz Ardilla hola")
        self.sintetizar.assert_awaited_once_with("hola", voces.VOCES["ardilla"])

    def test_una_sola_palabra_que_es_una_voz_se_dice(self):
        self.pedir("!voz robot")
        self.sintetizar.assert_awaited_once_with("robot", voces.VOCES["bigotes"])

    def test_viene_apagada(self):
        self.ajustes.quitar("voz")
        self.assertEqual(self.pedir("!voz hola"), textos.VOZ_APAGADA)
        self.sintetizar.assert_not_called()

    def test_uso_y_voces(self):
        self.assertEqual(self.pedir("!voz"), textos.VOZ_USO)
        self.assertEqual(self.pedir("!voz voces"), textos.VOCES_LISTA)
        self.assertEqual(self.pedir("!voces"), textos.VOCES_LISTA)
        self.sintetizar.assert_not_called()

    def test_no_dice_groserias_ni_textos_largos(self):
        self.assertEqual(self.pedir("!voz eres un idiota"), textos.VOZ_NO_LO_DIGO)
        self.assertEqual(self.pedir("!voz " + "miau " * 60),
                         textos.VOZ_LARGO.format(maximo=voz_comandos.MAXIMO_LETRAS))
        self.sintetizar.assert_not_called()

    def test_cada_persona_espera_entre_notas(self):
        self.pedir("!voz hola")
        self.assertTrue(self.pedir("!voz otra vez").startswith("Aún tengo la garganta ocupada"))
        #otra persona no espera
        self.assertEqual(self.pedir("!voz hola", autor_id="uid-2").audio, AUDIO)
        self.assertEqual(self.sintetizar.await_count, 2)

    def test_maximo_de_notas_al_dia_por_comunidad(self):
        hoy = tiempo.hoy().isoformat()
        self.db.guardar_ajuste("voz-notas:123", f"{hoy}|{voz_comandos.NOTAS_AL_DIA}")
        self.assertEqual(self.pedir("!voz hola"), textos.VOZ_LIMITE.format(limite=voz_comandos.NOTAS_AL_DIA))
        #otro día vuelve a tener voz
        self.db.guardar_ajuste("voz-notas:123", f"2000-01-01|{voz_comandos.NOTAS_AL_DIA}")
        self.assertEqual(self.pedir("!voz hola").audio, AUDIO)
        self.assertEqual(voz_comandos.notas_hoy(self.db, "123", hoy), 1)

    def test_si_el_servicio_de_voces_falla_avisa(self):
        self.sintetizar.side_effect = TimeoutError()
        self.assertEqual(self.pedir("!voz hola"), textos.VOZ_FALLO)


if __name__ == "__main__":
    unittest.main()
