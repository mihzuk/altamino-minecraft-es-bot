"""Los manejadores de eventos de AltAmino (websocket) y el vigilante, repartidos por temas:

- bigotes: la clase que lo junta todo y lo registra en el cliente
- envio: formato, mensajes partidos, imágenes, privados y "escribiendo..."
- mensajes: cada mensaje que llega (comandos, juegos, niveles...)
- miembros: entradas, salidas, invitaciones y borrados
- moderacion: automod y anti-raid
- cuenta: lo que hace Bigotes con su cuenta (en línea, check-in, seguir...)
- vigilante: las tareas que se repiten
- constantes: tiempos y límites (las pruebas los acortan)
"""

from bot.amino.eventos.bigotes import Bigotes
from bot.amino.eventos.constantes import *  # noqa: F403
from bot.amino.eventos.constantes import es_staff


def registrar(client, config, db, apagar=None) -> Bigotes:
    """Registra los manejadores de eventos en el cliente."""
    return Bigotes(client, config, db, apagar)


__all__ = ["Bigotes", "es_staff", "registrar"]
