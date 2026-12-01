"""Servicios de fuera de AltAmino: el estado de un servidor de Minecraft (!server), las
versiones nuevas del juego (para avisar en un chat) y la wiki de Minecraft en español (!wiki).

Solo se manda a esos servicios la dirección del servidor o el término que se busca; nada de la
comunidad ni de quien lo pide.
"""

import re
import time
from dataclasses import dataclass
from urllib.parse import quote, urlencode

import aiohttp

#estado de servidores de Minecraft Java (servicio gratuito, sin clave)
API_SERVIDOR = "https://api.mcsrvstat.us/3/{direccion}"
#la lista oficial de versiones del juego
API_VERSIONES = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
#el servicio de estado pide que cada programa diga quién es
AGENTE = "Bigotes-bot (bot de AltAmino)"
#la wiki de Minecraft en español (sus textos son CC BY-NC-SA 3.0: siempre se cita con enlace)
API_WIKI = "https://es.minecraft.wiki/api.php"
MAXIMO_RESUMEN = 450
ESPERA_MAXIMA = 10
#cuánto se recuerda el estado de un servidor, para no preguntar en cada mensaje
DURACION_MEMORIA = 60

#mc.ejemplo.com, mc.ejemplo.com:25566 o 123.45.67.89
_DIRECCION = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+(:\d{1,5})?$")


@dataclass(frozen=True)
class EstadoServidor:
    direccion: str
    encendido: bool
    jugadores: int = 0
    maximo: int = 0
    version: str | None = None
    #el mensaje del día del servidor, sin colores
    motd: str | None = None


def leer_direccion(texto: str) -> str | None:
    """La dirección en minúsculas si parece válida, o None."""
    texto = texto.strip().lower()
    for prefijo in ("http://", "https://"):
        texto = texto.removeprefix(prefijo)
    texto = texto.rstrip("/")
    if len(texto) > 100 or not _DIRECCION.match(texto):
        return None
    puerto = texto.rpartition(":")[2] if ":" in texto else None
    if puerto is not None and not 1 <= int(puerto) <= 65535:
        return None
    return texto


async def _pedir_json(url: str) -> dict:
    tiempo = aiohttp.ClientTimeout(total=ESPERA_MAXIMA)
    async with aiohttp.ClientSession(timeout=tiempo, headers={"User-Agent": AGENTE}) as sesion:
        async with sesion.get(url) as respuesta:
            respuesta.raise_for_status()
            return await respuesta.json(content_type=None)


_memoria: dict[str, tuple[EstadoServidor, float]] = {}


def leer_estado(direccion: str, datos: dict) -> EstadoServidor:
    if not datos.get("online"):
        return EstadoServidor(direccion, False)
    jugadores = datos.get("players") or {}
    motd = " ".join(linea.strip() for linea in (datos.get("motd") or {}).get("clean", []) if linea.strip())
    return EstadoServidor(
        direccion, True, int(jugadores.get("online") or 0), int(jugadores.get("max") or 0),
        datos.get("version"), motd or None,
    )


async def estado_servidor(direccion: str) -> EstadoServidor:
    """Pregunta por un servidor. Lanza una excepción si el servicio no responde."""
    guardado = _memoria.get(direccion)
    if guardado and time.time() - guardado[1] < DURACION_MEMORIA:
        return guardado[0]
    estado = leer_estado(direccion, await _pedir_json(API_SERVIDOR.format(direccion=direccion)))
    _memoria[direccion] = (estado, time.time())
    return estado


async def ultimas_versiones() -> tuple[str | None, str | None]:
    """(última versión estable, última snapshot) de Minecraft Java."""
    datos = await _pedir_json(API_VERSIONES)
    ultimas = datos.get("latest") or {}
    return ultimas.get("release"), ultimas.get("snapshot")


@dataclass(frozen=True)
class ArticuloWiki:
    titulo: str
    resumen: str
    enlace: str


_memoria_wiki: dict[str, tuple[ArticuloWiki | None, float]] = {}


def leer_articulo(datos: dict) -> ArticuloWiki | None:
    paginas = (datos.get("query") or {}).get("pages") or []
    if not paginas:
        return None
    pagina = paginas[0]
    resumen = " ".join((pagina.get("extract") or "").split())
    if len(resumen) > MAXIMO_RESUMEN:
        corte = resumen.rfind(". ", 0, MAXIMO_RESUMEN)
        resumen = resumen[:corte + 1] if corte > 0 else resumen[:MAXIMO_RESUMEN].rstrip() + "..."
    enlace = pagina.get("fullurl") or ("https://es.minecraft.wiki/w/" + quote(pagina["title"].replace(" ", "_")))
    return ArticuloWiki(pagina["title"], resumen, enlace)


async def buscar_wiki(termino: str) -> ArticuloWiki | None:
    """El artículo que mejor encaja con lo que se busca, o None si no hay ninguno. Lanza una
    excepción si la wiki no responde."""
    termino = " ".join(termino.split())[:100]
    clave = termino.lower()
    guardado = _memoria_wiki.get(clave)
    if guardado and time.time() - guardado[1] < 6 * 60 * 60:
        return guardado[0]
    parametros = {
        "action": "query", "generator": "search", "gsrsearch": termino, "gsrlimit": "1",
        "gsrnamespace": "0", "prop": "extracts|info", "inprop": "url", "exintro": "1",
        "explaintext": "1", "exsentences": "3", "redirects": "1", "format": "json", "formatversion": "2",
    }
    articulo = leer_articulo(await _pedir_json(API_WIKI + "?" + urlencode(parametros)))
    _memoria_wiki[clave] = (articulo, time.time())
    return articulo


def olvidar() -> None:
    """Borra la memoria de servidores y de la wiki (para las pruebas)."""
    _memoria.clear()
    _memoria_wiki.clear()
