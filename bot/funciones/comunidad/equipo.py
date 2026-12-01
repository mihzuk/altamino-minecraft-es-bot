"""El staff actual de la comunidad (líderes y curadores), tal como está en AltAmino.

Se pregunta a AltAmino y se recuerda unos minutos, para no consultarlo en cada bienvenida. Si
lo recordado ya es viejo, se devuelve igual al momento (la bienvenida no espera) y se pregunta de
nuevo por detrás.
"""

import asyncio
import logging
import time
from dataclasses import dataclass

from bot.amino import api

log = logging.getLogger("bot")

#cuánto se recuerda la lista del staff
DURACION_MEMORIA = 600


@dataclass(frozen=True)
class Equipo:
    lideres: list[str]
    curadores: list[str]

    @property
    def vacio(self) -> bool:
        return not self.lideres and not self.curadores


_memoria: dict[str, tuple[Equipo, float]] = {}


#las consultas que se están haciendo por detrás (se guardan para que no se pierdan a medias)
_pendientes: set[asyncio.Task] = set()


async def actual(sub_client, com_id) -> Equipo:
    """Los nicks de los líderes y curadores. Si AltAmino no responde, lo último que se supo
    (o nadie, si nunca se pudo preguntar)."""
    clave = str(com_id)
    guardado = _memoria.get(clave)
    if guardado and time.time() - guardado[1] < DURACION_MEMORIA:
        return guardado[0]
    if guardado:
        #viejo: se usa ya y se actualiza por detrás
        if not any(t.get_name() == clave for t in _pendientes):
            tarea = asyncio.create_task(_consultar(sub_client, com_id), name=clave)
            _pendientes.add(tarea)
            tarea.add_done_callback(_pendientes.discard)
        return guardado[0]
    return await _consultar(sub_client, com_id)


async def _consultar(sub_client, com_id) -> Equipo:
    clave = str(com_id)
    guardado = _memoria.get(clave)
    try:
        #las dos a la vez
        lideres, curadores = await asyncio.gather(api.miembros(sub_client, com_id, "leaders"),
                                                  api.miembros(sub_client, com_id, "curators"))
    except Exception as error:
        log.warning("No pude ver el staff de la comunidad %s: %s", com_id, error)
        return guardado[0] if guardado else Equipo([], [])
    equipo = Equipo([p.get("nickname") for p in lideres if p.get("nickname")],
                    [p.get("nickname") for p in curadores if p.get("nickname")])
    _memoria[clave] = (equipo, time.time())
    return equipo


def olvidar() -> None:
    """Borra la memoria (para las pruebas)."""
    _memoria.clear()
