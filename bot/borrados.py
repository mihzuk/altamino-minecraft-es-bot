"""Registro de mensajes borrados, solo en memoria, para que el staff pueda moderar.

Nada de esto se guarda en disco: al apagar el bot se olvida todo, y lo que tiene más
de una hora se descarta solo.
"""

import time
from collections import OrderedDict, deque
from dataclasses import dataclass

#cuánto tiempo recuerda el bot un mensaje, en segundos
DURACION = 3600
#cuántos mensajes recientes guarda por chat, para poder recuperar el que se borre
MAX_RECIENTES = 300
#cuántos borrados guarda por chat
MAX_BORRADOS = 30
#los textos muy largos se cortan para no llenar el chat
MAX_LARGO = 200


@dataclass(frozen=True)
class Borrado:
    autor: str
    texto: str
    hora: float
    #True si lo quitó el staff o AltAmino, False si lo borró su autor
    por_moderacion: bool


class RegistroBorrados:
    def __init__(self, reloj=None):
        #el reloj se puede cambiar en las pruebas
        self._reloj = reloj or time.time
        self._recientes: dict[str, OrderedDict] = {}
        self._borrados: dict[str, deque] = {}

    def guardar(self, chat_id: str, message_id: str | None, autor: str, texto: str | None) -> None:
        if not chat_id or not message_id:
            return
        self._limpiar(chat_id)
        recientes = self._recientes.setdefault(chat_id, OrderedDict())
        recientes[message_id] = (autor, texto or "", self._reloj())
        while len(recientes) > MAX_RECIENTES:
            recientes.popitem(last=False)

    def marcar_borrado(self, chat_id: str, message_id: str | None, por_moderacion: bool) -> bool:
        """Pasa el mensaje a la lista de borrados. False si el bot no lo había visto."""
        self._limpiar(chat_id)
        guardado = self._recientes.get(chat_id, {}).pop(message_id, None)
        if guardado is None:
            return False
        autor, texto, _ = guardado
        if len(texto) > MAX_LARGO:
            texto = texto[:MAX_LARGO] + "…"
        borrados = self._borrados.setdefault(chat_id, deque(maxlen=MAX_BORRADOS))
        borrados.append(Borrado(autor, texto, self._reloj(), por_moderacion))
        return True

    def ultimos(self, chat_id: str, cantidad: int) -> list[Borrado]:
        """Los últimos borrados del chat, del más antiguo al más nuevo, sin los caducados."""
        self._limpiar(chat_id)
        return list(self._borrados.get(chat_id, ()))[-cantidad:]

    def _limpiar(self, chat_id: str) -> None:
        limite = self._reloj() - DURACION
        borrados = self._borrados.get(chat_id)
        while borrados and borrados[0].hora < limite:
            borrados.popleft()
        recientes = self._recientes.get(chat_id)
        while recientes:
            primero = next(iter(recientes.values()))
            if primero[2] >= limite:
                break
            recientes.popitem(last=False)
