"""La sala de proyección de AltAmino: Bigotes la abre y pone vídeos de YouTube.

Cómo funciona: quien la abre es el presentador y manda una lista de vídeos de YouTube (cuál
suena y si está en pausa); AltAmino se la reparte a todos. OJO (leído en el código de la app,
zarpa#54): el vídeo no lo reproduce cada móvil, sino el del presentador, que lo transmite por
Agora; los demás solo ven esa transmisión. Bigotes solo manda la lista, así que a los demás les
sale «cargando». Además AltAmino firma el canal de Agora con un App ID distinto del de su app, y
hoy nadie recibe la transmisión de ningún presentador. Hasta que AltAmino lo arregle, la sala
sirve para compartir la lista; para que se vea, Bigotes tendría que transmitir por Agora.

- La cola es lo que suena (el primero) y lo que viene: los vídeos vistos se quitan.
- La sala se mantiene abierta avisando a AltAmino cada LATIDO segundos.
- AltAmino no dice cuándo acaba un vídeo: con la duración que da YouTube, Bigotes pasa solo al
  siguiente de la cola.
- Si no suena nada durante INACTIVIDAD segundos (o lleva PAUSA_MAXIMA en pausa), la sala se
  cierra sola.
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
#los vídeos que caben en la cola de una sala (contando el que suena)
MAXIMO_COLA = 30
#segundos de margen al acabar un vídeo antes de pasar al siguiente (lo que tarda en cargar)
MARGEN_FIN = 8
#la sala se cierra sola tras estos segundos sin nada sonando, o tras estos en pausa
INACTIVIDAD = 180
PAUSA_MAXIMA = 600
#lo que se espera entre abrir la sala y pedir su canal, y entre eso y mandar la lista (como la app)
ESPERA_ABRIR = 3.0
ESPERA_CANAL = 2.0


class ClienteSalas(Protocol):
    """Lo que Bigotes necesita del cliente de AltAmino (la librería zarpa)."""

    async def start_screening_room(self, chatId: str, comId: int) -> None: ...
    async def fetch_live_channel(self, chatId: str, comId: int) -> None: ...
    async def set_screening_playlist(self, chatId: str, comId: int, videos: list, index: int = 0,
                                     playing: bool = True) -> None: ...
    async def join_live_chat(self, chatId: str, comId: int | None = None, as_viewer: bool = False) -> None: ...
    async def leave_live_chat(self, chatId: str, comId: int) -> None: ...


@dataclass(frozen=True)
class EnCola:
    video: Video
    #quien lo puso (puede quitarlo aunque no sea staff)
    autor: str


@dataclass
class Sala:
    com_id: str
    chat_id: str
    #quien la abrió (puede cerrarla aunque no sea staff)
    abrio: str
    #el primero es el que suena; el resto, lo que viene
    cola: list[EnCola] = field(default_factory=list)
    sonando: bool = True
    #cuánto lleva sonando el vídeo actual (sin contar las pausas) hasta la última vez que arrancó
    sonado: float = 0.0
    #cuándo arrancó por última vez (None si está en pausa o no hay vídeo)
    desde: float | None = None
    #desde cuándo no suena nada o está en pausa (para cerrarla sola)
    quieta_desde: float = 0.0
    ultimo_latido: float = 0.0

    def actual(self) -> Video | None:
        return self.cola[0].video if self.cola else None

    def siguientes(self) -> list[Video]:
        return [pedido.video for pedido in self.cola[1:]]

    def transcurrido(self, ahora: float) -> float:
        return self.sonado + (ahora - self.desde if self.desde is not None else 0.0)


@dataclass(frozen=True)
class Suceso:
    """Lo que pasa solo en una sala y se anuncia en su chat."""

    sala: Sala
    #el vídeo que empieza a sonar al acabar el anterior (None si la sala se cerró sola)
    siguiente: Video | None = None
    #si se cerró sola: "inactiva" (nada sonando) o "pausa" (mucho tiempo en pausa)
    cerrada: str | None = None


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
        ahora = self._reloj()
        sala = Sala(com_id, chat_id, autor_id, ultimo_latido=ahora, quieta_desde=ahora)
        self.salas[chat_id] = sala
        return sala

    async def _mandar(self, cliente: ClienteSalas, sala: Sala) -> None:
        await cliente.set_screening_playlist(sala.chat_id, int(sala.com_id),
                                             [(p.video.id, p.video.titulo, p.video.duracion) for p in sala.cola], 0,
                                             sala.sonando)

    def _arrancar(self, sala: Sala) -> None:
        sala.sonando, sala.sonado, sala.desde = True, 0.0, self._reloj()

    async def poner(self, cliente: ClienteSalas, sala: Sala, video: Video, autor_id: str) -> int | None:
        """Añade un vídeo a la cola: cuántos tiene delante (0 si empieza a sonar ya), o None si
        no cabe."""
        if len(sala.cola) >= MAXIMO_COLA:
            return None
        sala.cola.append(EnCola(video, autor_id))
        if len(sala.cola) == 1:
            self._arrancar(sala)
        await self._mandar(cliente, sala)
        return len(sala.cola) - 1

    async def quitar(self, cliente: ClienteSalas, sala: Sala, numero: int) -> EnCola | None:
        """Quita el vídeo número `numero` de lo que viene (1 es el siguiente, como en !cola).
        None si no existe."""
        if not 1 <= numero < len(sala.cola):
            return None
        quitado = sala.cola.pop(numero)
        await self._mandar(cliente, sala)
        return quitado

    async def saltar(self, cliente: ClienteSalas, sala: Sala) -> Video | None:
        """Quita el vídeo que suena y pone el siguiente. None si no hay siguiente (entonces no
        cambia nada: el que suena sigue)."""
        if len(sala.cola) < 2:
            return None
        return await self._terminar(cliente, sala)

    async def _terminar(self, cliente: ClienteSalas, sala: Sala) -> Video | None:
        """El vídeo que suena acabó: lo quita y pone el siguiente. None si no hay más (la cola
        se queda vacía y la sala, quieta)."""
        sala.cola.pop(0)
        if not sala.cola:
            sala.desde, sala.quieta_desde = None, self._reloj()
            return None
        self._arrancar(sala)
        await self._mandar(cliente, sala)
        return sala.actual()

    async def pausar(self, cliente: ClienteSalas, sala: Sala) -> bool:
        """Pausa el vídeo. False si no había nada sonando."""
        if not sala.sonando or sala.actual() is None:
            return False
        ahora = self._reloj()
        sala.sonado, sala.desde, sala.sonando, sala.quieta_desde = sala.transcurrido(ahora), None, False, ahora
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

    async def mantener(self, cliente: ClienteSalas) -> list[Suceso]:
        """Lo que hace el vigilante cada pocos segundos en cada sala: avisa a AltAmino de que
        Bigotes sigue en ella, pasa al siguiente vídeo cuando acaba uno y la cierra si lleva mucho
        tiempo quieta. Devuelve lo que hay que anunciar en cada chat."""
        ahora = self._reloj()
        sucesos = []
        for sala in list(self.salas.values()):
            if sala.actual() is None and ahora - sala.quieta_desde >= INACTIVIDAD:
                await self.cerrar(cliente, sala.chat_id)
                sucesos.append(Suceso(sala, cerrada="inactiva"))
                continue
            if not sala.sonando and ahora - sala.quieta_desde >= PAUSA_MAXIMA:
                await self.cerrar(cliente, sala.chat_id)
                sucesos.append(Suceso(sala, cerrada="pausa"))
                continue
            if ahora - sala.ultimo_latido >= LATIDO:
                await cliente.join_live_chat(sala.chat_id, int(sala.com_id))
                sala.ultimo_latido = ahora
            video = sala.actual()
            if not sala.sonando or video is None or video.duracion is None:
                continue
            if sala.transcurrido(ahora) < video.duracion + MARGEN_FIN:
                continue
            siguiente = await self._terminar(cliente, sala)
            if siguiente is not None:
                sucesos.append(Suceso(sala, siguiente=siguiente))
        return sucesos
