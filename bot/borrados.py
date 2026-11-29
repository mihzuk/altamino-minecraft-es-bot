"""Registro de mensajes borrados, solo en memoria, para que el staff pueda moderar.

Nada de esto se guarda en disco: al apagar el bot se olvida todo, y lo que tiene más
de una hora se descarta solo.

AltAmino no avisa al bot cuando se borra un mensaje: lo que hace es dejarlo en el
historial del chat con tipo 100 y sin texto. Por eso, al pedir !borrados, Bigotes mira el
historial y compara con los mensajes que recuerda.
"""

import time
from collections import OrderedDict, deque
from dataclasses import dataclass

#cuánto tiempo recuerda el bot un mensaje, en segundos
DURACION = 3600
#cuántos mensajes del historial mira al pedir !borrados
MENSAJES_HISTORIAL = 100
#tipos con los que aparece un mensaje borrado en el historial.
#100 = lo borró su autor; el resto, la moderación
TIPOS_BORRADO = {100: False, 117: True, 118: True, 119: True}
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
        #la hora que se guarda es la de cuando se envió el mensaje
        autor, texto, enviado = guardado
        if len(texto) > MAX_LARGO:
            texto = texto[:MAX_LARGO] + "…"
        borrados = self._borrados.setdefault(chat_id, deque(maxlen=MAX_BORRADOS))
        borrados.append(Borrado(autor, texto, enviado, por_moderacion))
        #se muestran en el orden en que se enviaron
        self._borrados[chat_id] = deque(sorted(borrados, key=lambda b: b.hora), maxlen=MAX_BORRADOS)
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

    def revisar_historial(self, chat_id: str, mensajes: list[dict]) -> int:
        """Marca como borrados los mensajes que recuerdo y que en el historial salen borrados.

        Devuelve cuántos ha encontrado nuevos.
        """
        nuevos = 0
        for m in mensajes:
            tipo = m.get("type")
            if tipo in TIPOS_BORRADO and self.marcar_borrado(chat_id, m.get("messageId"), TIPOS_BORRADO[tipo]):
                nuevos += 1
        return nuevos


async def historial(sub_client, com_id, chat_id: str, cantidad: int = MENSAJES_HISTORIAL) -> list[dict]:
    """Los últimos mensajes del chat. La librería no trae esta función, así que llamo yo al servidor."""
    ruta = f"/x{com_id}/s/chat/thread/{chat_id}/message?v=2&pagingType=t&size={cantidad}"
    respuesta = await sub_client.req.make_async_request("GET", ruta)
    return (await respuesta.json()).get("messageList", [])
