"""La sala de proyección de AltAmino: Bigotes la abre y pone vídeos de YouTube.

Cómo funciona (probado en vivo): la sala no transmite vídeo. Quien la abre es el presentador y
manda una lista de vídeos de YouTube (cuál suena y si está en pausa); AltAmino se la reparte a
todos y cada móvil reproduce el vídeo por su cuenta. Por eso Bigotes no descarga nada.

- La sala se mantiene abierta avisando a AltAmino cada LATIDO segundos.
- AltAmino no dice cuándo acaba un vídeo: con la duración que da YouTube, Bigotes pasa solo al
  siguiente de la cola.
- Todo es en memoria: si Bigotes se reinicia, la sala se cierra sola y hay que volver a abrirla.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from bot.funciones.salas.youtube import Video

#cada cuánto se avisa a AltAmino de que Bigotes sigue en la sala (la app lo hace cada ~50 s)
LATIDO = 50
#los vídeos que caben en la cola de una sala
MAXIMO_COLA = 30
#segundos de margen al acabar un vídeo antes de pasar al siguiente (lo que tarda en cargar)
MARGEN_FIN = 8
#lo que se espera entre abrir la sala y pedir su canal, y entre eso y mandar la lista (como la app)
ESPERA_ABRIR = 3.0
ESPERA_CANAL = 2.0


class ClienteSalas(Protocol):
    """Lo que Bigotes necesita del cliente de AltAmino (el fork de altamino.py)."""

    async def start_screening_room(self, chatId: str, comId: int) -> None: ...
    async def fetch_live_channel(self, chatId: str, comId: int) -> None: ...
    async def set_screening_playlist(self, chatId: str, comId: int, videos: list, index: int = 0,
                                     playing: bool = True) -> None: ...
    async def join_live_chat(self, chatId: str, comId: int | None = None, as_viewer: bool = False) -> None: ...
    async def leave_live_chat(self, chatId: str, comId: int) -> None: ...


@dataclass
class Sala:
    com_id: str
    chat_id: str
    #quien la abrió (puede cerrarla aunque no sea staff)
    abrio: str
    videos: list[Video] = field(default_factory=list)
    indice: int = 0
    sonando: bool = True
    #cuánto lleva sonando el vídeo actual (sin contar las pausas) hasta la última vez que arrancó
    sonado: float = 0.0
    #cuándo arrancó por última vez (None si está en pausa o no hay vídeo)
    desde: float | None = None
    ultimo_latido: float = 0.0
    #True si la cola se acabó: el próximo vídeo que se ponga empieza a sonar al momento
    parada: bool = False

    def actual(self) -> Video | None:
        return self.videos[self.indice] if 0 <= self.indice < len(self.videos) else None

    def siguientes(self) -> list[Video]:
        return self.videos[self.indice + 1:]

    def transcurrido(self, ahora: float) -> float:
        return self.sonado + (ahora - self.desde if self.desde is not None else 0.0)


class GestorSalas:
    """Las salas de proyección abiertas, una por chat."""

    def __init__(self, reloj: Callable[[], float] = time.monotonic, dormir=asyncio.sleep):
        self.salas: dict[str, Sala] = {}
        self._reloj = reloj
        self._dormir = dormir

    def de(self, chat_id: str) -> Sala | None:
        return self.salas.get(chat_id)

    async def abrir(self, cliente: ClienteSalas, com_id: str, chat_id: str, autor_id: str) -> Sala:
        """Abre la sala en el chat (o devuelve la que ya hay)."""
        sala = self.salas.get(chat_id)
        if sala is not None:
            return sala
        await cliente.start_screening_room(chat_id, int(com_id))
        await self._dormir(ESPERA_ABRIR)
        await cliente.fetch_live_channel(chat_id, int(com_id))
        await self._dormir(ESPERA_CANAL)
        sala = Sala(com_id, chat_id, autor_id, ultimo_latido=self._reloj())
        self.salas[chat_id] = sala
        return sala

    async def _mandar(self, cliente: ClienteSalas, sala: Sala) -> None:
        await cliente.set_screening_playlist(sala.chat_id, int(sala.com_id),
                                             [(v.id, v.titulo) for v in sala.videos], sala.indice, sala.sonando)

    def _arrancar(self, sala: Sala, indice: int) -> None:
        sala.indice, sala.sonando, sala.sonado, sala.desde = indice, True, 0.0, self._reloj()
        sala.parada = False

    async def poner(self, cliente: ClienteSalas, sala: Sala, video: Video) -> int | None:
        """Añade un vídeo a la cola: cuántos tiene delante (0 si empieza a sonar ya), o None si
        no cabe."""
        if len(sala.videos) >= MAXIMO_COLA:
            #los ya vistos dejan sitio
            del sala.videos[:sala.indice]
            sala.indice = 0
            if len(sala.videos) >= MAXIMO_COLA:
                return None
        vacia = sala.actual() is None
        sala.videos.append(video)
        #si no sonaba nada (cola vacía o ya terminada), empieza este
        if vacia or sala.parada:
            self._arrancar(sala, len(sala.videos) - 1)
        await self._mandar(cliente, sala)
        return len(sala.videos) - 1 - sala.indice

    async def saltar(self, cliente: ClienteSalas, sala: Sala) -> Video | None:
        """Pasa al siguiente vídeo. None si no hay más."""
        if sala.indice + 1 >= len(sala.videos):
            return None
        self._arrancar(sala, sala.indice + 1)
        await self._mandar(cliente, sala)
        return sala.actual()

    async def pausar(self, cliente: ClienteSalas, sala: Sala) -> bool:
        """Pausa el vídeo. False si no había nada sonando."""
        if not sala.sonando or sala.actual() is None:
            return False
        sala.sonado, sala.desde, sala.sonando = sala.transcurrido(self._reloj()), None, False
        await self._mandar(cliente, sala)
        return True

    async def reanudar(self, cliente: ClienteSalas, sala: Sala) -> bool:
        """Sigue con el vídeo pausado. False si no estaba en pausa."""
        if sala.sonando or sala.actual() is None:
            return False
        sala.sonando, sala.desde = True, self._reloj()
        await self._mandar(cliente, sala)
        return True

    async def cerrar(self, cliente: ClienteSalas, chat_id: str) -> bool:
        """Sale de la sala y la olvida. False si no había una abierta."""
        sala = self.salas.pop(chat_id, None)
        if sala is None:
            return False
        await cliente.leave_live_chat(chat_id, int(sala.com_id))
        return True

    async def mantener(self, cliente: ClienteSalas) -> list[tuple[Sala, Video]]:
        """Lo que hace el vigilante cada pocos segundos: avisa a AltAmino de que Bigotes sigue en
        cada sala y pasa al siguiente vídeo cuando acaba uno. Devuelve los vídeos que empiezan
        así, para anunciarlos en su chat."""
        ahora = self._reloj()
        empiezan = []
        for sala in list(self.salas.values()):
            if ahora - sala.ultimo_latido >= LATIDO:
                await cliente.join_live_chat(sala.chat_id, int(sala.com_id))
                sala.ultimo_latido = ahora
            video = sala.actual()
            if sala.parada or not sala.sonando or video is None or video.duracion is None:
                continue
            if sala.transcurrido(ahora) < video.duracion + MARGEN_FIN:
                continue
            siguiente = await self.saltar(cliente, sala)
            if siguiente is not None:
                empiezan.append((sala, siguiente))
            else:
                #se acabó la cola: el próximo !poner empieza a sonar al momento
                sala.parada, sala.desde = True, None
        return empiezan
