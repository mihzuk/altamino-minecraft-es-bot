"""Buscar vídeos de YouTube para la sala de proyección.

Solo se busca el ID, el título y la duración: no se descarga nada. Cada móvil reproduce el
vídeo por su cuenta (la sala de proyección de AltAmino es una lista de YouTube compartida).
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass

log = logging.getLogger(__name__)

#el ID de un vídeo de YouTube en sus enlaces: youtu.be/ID, watch?v=ID, shorts/ID, embed/ID, live/ID
PATRON_ID = re.compile(
    r"(?:youtu\.be/|youtube\.com/(?:watch\?(?:\S*&)?v=|shorts/|embed/|live/))([\w-]{11})"
)
#el título que se pone si YouTube no deja leer el de un enlace
SIN_TITULO = "Vídeo de YouTube"
#los títulos muy largos se recortan (se ven en la lista de la sala y en !cola)
MAXIMO_TITULO = 80


@dataclass(frozen=True)
class Video:
    id: str
    titulo: str
    #en segundos; None si no se sabe (entonces no se pasa solo al siguiente)
    duracion: int | None = None


def id_de_enlace(texto: str) -> str | None:
    """El ID del vídeo si el texto es un enlace de YouTube, o None."""
    encontrado = PATRON_ID.search(texto)
    return encontrado.group(1) if encontrado else None


def _titulo(texto: str | None) -> str:
    texto = " ".join((texto or "").split()) or SIN_TITULO
    return texto if len(texto) <= MAXIMO_TITULO else texto[:MAXIMO_TITULO - 1] + "…"


def _duracion(valor) -> int | None:
    try:
        return int(valor) if valor else None
    except (TypeError, ValueError):
        return None


def de_resultado(info: dict | None) -> Video | None:
    """El vídeo de lo que devuelve yt-dlp (una búsqueda o un vídeo suelto), o None."""
    if not info:
        return None
    if info.get("entries") is not None:
        entradas = [e for e in info["entries"] if e]
        if not entradas:
            return None
        info = entradas[0]
    video_id = info.get("id")
    if not isinstance(video_id, str) or not re.fullmatch(r"[\w-]{11}", video_id):
        return None
    return Video(video_id, _titulo(info.get("title")), _duracion(info.get("duration")))


def _buscar(consulta: str) -> Video | None:
    #yt-dlp se carga solo al usarlo: el resto del bot arranca igual de rápido
    from yt_dlp import YoutubeDL

    video_id = id_de_enlace(consulta)
    objetivo = f"https://www.youtube.com/watch?v={video_id}" if video_id else f"ytsearch1:{consulta}"
    opciones = {"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": True,
                "noplaylist": True}
    try:
        with YoutubeDL(opciones) as ydl:
            encontrado = de_resultado(ydl.extract_info(objetivo, download=False))
    except Exception as error:
        log.warning("YouTube no contestó a la búsqueda: %s", error)
        encontrado = None
    #con un enlace, aunque YouTube no deje leer el título, el vídeo se puede poner igual
    if encontrado is None and video_id:
        return Video(video_id, SIN_TITULO)
    return encontrado


async def buscar(consulta: str) -> Video | None:
    """Busca en YouTube (o lee un enlace) sin bloquear al bot. None si no encuentra nada."""
    consulta = consulta.strip()
    if not consulta:
        return None
    return await asyncio.to_thread(_buscar, consulta)
