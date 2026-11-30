"""Propuestas de matrimonio pendientes (!casarse). Solo en memoria: duran unos minutos.

Las parejas ya casadas se guardan en la base de datos.
"""

import time
from dataclasses import dataclass

#segundos que tiene la otra persona para !aceptar o !rechazar
DURACION = 300


@dataclass(frozen=True)
class Propuesta:
    com_id: str
    de_id: str
    de_nick: str | None
    para_id: str
    para_nick: str | None
    termina: float


class GestorPropuestas:
    def __init__(self, reloj=None):
        self._reloj = reloj or time.time
        #(comunidad, a quién se le pide) -> propuesta
        self._propuestas: dict[tuple[str, str], Propuesta] = {}

    def proponer(self, com_id, de_id: str, de_nick: str | None, para_id: str,
                 para_nick: str | None) -> Propuesta:
        com_id = str(com_id)
        #quien propone solo puede tener una propuesta en marcha: la nueva sustituye a la anterior
        for clave, propuesta in list(self._propuestas.items()):
            if propuesta.com_id == com_id and propuesta.de_id == de_id:
                del self._propuestas[clave]
        propuesta = Propuesta(com_id, de_id, de_nick, para_id, para_nick, self._reloj() + DURACION)
        self._propuestas[(com_id, para_id)] = propuesta
        return propuesta

    def pendiente(self, com_id, para_id: str) -> Propuesta | None:
        """La propuesta que ha recibido alguien, si sigue en plazo."""
        propuesta = self._propuestas.get((str(com_id), para_id))
        if propuesta is None:
            return None
        if propuesta.termina <= self._reloj():
            del self._propuestas[(str(com_id), para_id)]
            return None
        return propuesta

    def quitar(self, com_id, para_id: str) -> Propuesta | None:
        propuesta = self.pendiente(com_id, para_id)
        self._propuestas.pop((str(com_id), para_id), None)
        return propuesta
