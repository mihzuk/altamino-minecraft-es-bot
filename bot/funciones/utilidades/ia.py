"""La IA de Bigotes: contesta con su personalidad a !bigotes y a quien le menciona.

Usa cualquier servicio compatible con la API de chat de OpenAI (por defecto, Groq, que tiene un
plan gratuito). La clave va solo en el .env (BOT_IA_CLAVE). Al servicio se manda la pregunta, el
apodo de quien pregunta y los últimos mensajes de esa conversación con Bigotes; nada más.

Para no gastar el plan gratuito hay un límite de preguntas por persona y día, y otro para toda
la comunidad.
"""

import re
import time
from collections import deque

import aiohttp

from bot import datos
from bot.nucleo import tiempo

ESPERA_MAXIMA = 20
#cuántos mensajes de cada chat se recuerdan (preguntas y respuestas) y durante cuánto
MEMORIA_MENSAJES = 8
MEMORIA_SEGUNDOS = 30 * 60
#lo máximo que se deja escribir a la IA y lo máximo que se le manda de una pregunta
MAXIMO_RESPUESTA = 700
MAXIMO_PREGUNTA = 500
#preguntas al día entre toda la comunidad
LIMITE_GLOBAL = 300

_INVISIBLES = re.compile("[​-‏‪-‮]")
#los modelos que piensan antes de contestar (como gpt-oss): se les pide pensar poco
_RAZONADORES = ("gpt-oss", "qwen3", "deepseek-r1")


class ErrorIA(Exception):
    """tipo: "limite" (el servicio está saturado o se acabó el plan) o "fallo"."""

    def __init__(self, tipo: str, detalle: str = ""):
        super().__init__(detalle or tipo)
        self.tipo = tipo


def limpiar_pregunta(texto: str, nick_bot: str | None = None) -> str:
    """Quita las marcas invisibles de las menciones y la propia mención a Bigotes."""
    texto = _INVISIBLES.sub("", texto or "")
    if nick_bot:
        texto = re.sub(rf"@{re.escape(nick_bot)}\b", "", texto, flags=re.IGNORECASE)
    return " ".join(texto.split())[:MAXIMO_PREGUNTA]


def usos_hoy(db, com_id: str, user_id: str) -> int:
    fila = db.fila("SELECT usos FROM ia_uso WHERE com_id = ? AND user_id = ? AND dia = ?",
                   (str(com_id), user_id, tiempo.hoy().isoformat()))
    return fila["usos"] if fila else 0


def usos_totales_hoy(db, com_id: str) -> int:
    fila = db.fila("SELECT COALESCE(SUM(usos), 0) AS total FROM ia_uso WHERE com_id = ? AND dia = ?",
                   (str(com_id), tiempo.hoy().isoformat()))
    return fila["total"]


def sumar_uso(db, com_id: str, user_id: str) -> None:
    db.ejecutar("INSERT INTO ia_uso (com_id, user_id, dia, usos) VALUES (?, ?, ?, 1) "
                "ON CONFLICT (com_id, user_id, dia) DO UPDATE SET usos = usos + 1",
                (str(com_id), user_id, tiempo.hoy().isoformat()))


class IA:
    def __init__(self, clave: str, url: str, personalidad: str | None = None, pedir=None):
        self._clave = clave
        self._url = url
        self._personalidad = personalidad
        #si se da al crearla, manda sobre la del tema de cada comunidad
        self._fija = personalidad
        #para las pruebas: una función async (url, cabeceras, cuerpo) -> (estado, json)
        self._pedir = pedir or _pedir_http
        self._memoria: dict[str, deque] = {}
        self._ultima: dict[str, float] = {}

    @property
    def disponible(self) -> bool:
        return bool(self._clave)

    @property
    def personalidad(self) -> str:
        if self._personalidad is None:
            self._personalidad = datos.texto("personalidad.txt").strip()
        return self._personalidad

    def olvidar(self, chat_id: str) -> None:
        self._memoria.pop(chat_id, None)
        self._ultima.pop(chat_id, None)

    def _historial(self, chat_id: str) -> deque:
        if time.time() - self._ultima.get(chat_id, 0) > MEMORIA_SEGUNDOS:
            self._memoria.pop(chat_id, None)
        return self._memoria.setdefault(chat_id, deque(maxlen=MEMORIA_MENSAJES))

    async def preguntar(self, chat_id: str, nick: str | None, pregunta: str, modelo: str,
                        personalidad: str | None = None) -> str:
        """La respuesta de Bigotes, con la personalidad del tema de la comunidad (si no se da,
        la de siempre). Lanza ErrorIA si el servicio falla."""
        historial = self._historial(chat_id)
        mensaje = {"role": "user", "content": f"{nick or 'Alguien'}: {pregunta}"}
        cuerpo = {
            "model": modelo,
            "messages": [{"role": "system", "content": self._fija or personalidad or self.personalidad},
                         *historial, mensaje],
            "max_completion_tokens": 600,
            "temperature": 0.8,
        }
        if any(nombre in modelo for nombre in _RAZONADORES):
            cuerpo["reasoning_effort"] = "low"
        cabeceras = {"Authorization": f"Bearer {self._clave}", "Content-Type": "application/json"}
        try:
            estado, datos = await self._pedir(self._url, cabeceras, cuerpo)
        except Exception as error:
            raise ErrorIA("fallo", type(error).__name__) from error
        if estado == 429:
            raise ErrorIA("limite")
        if estado != 200:
            #el detalle del error (sin la clave) para el registro
            detalle = ((datos or {}).get("error") or {}).get("message", "") if isinstance(datos, dict) else ""
            raise ErrorIA("fallo", f"HTTP {estado} {detalle}"[:200])
        try:
            respuesta = (datos or {})["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as error:
            raise ErrorIA("fallo", "respuesta rara") from error
        #por si el modelo deja su razonamiento entre etiquetas
        respuesta = re.sub(r"<think>.*?</think>", "", respuesta, flags=re.DOTALL).strip()
        if not respuesta:
            raise ErrorIA("fallo", "respuesta vacía")
        respuesta = respuesta[:MAXIMO_RESPUESTA]
        historial.append(mensaje)
        historial.append({"role": "assistant", "content": respuesta})
        self._ultima[chat_id] = time.time()
        return respuesta


async def _pedir_http(url: str, cabeceras: dict, cuerpo: dict) -> tuple[int, dict | None]:
    espera = aiohttp.ClientTimeout(total=ESPERA_MAXIMA)
    async with aiohttp.ClientSession(timeout=espera) as sesion, \
            sesion.post(url, json=cuerpo, headers=cabeceras) as respuesta:
        try:
            datos = await respuesta.json(content_type=None)
        except Exception:
            datos = None
        return respuesta.status, datos
