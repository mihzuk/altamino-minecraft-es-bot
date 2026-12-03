"""Lo que usan todos los textos: el nombre del bot, el prefijo de los comandos y los nicks."""

from bot.dibujo.estilo import (
    limpiar_nick,
)

#el bot habla como Bigotes: un gato guardián, algo presumido, que espanta a los creepers
NOMBRE_BOT = "Bigotes"

#si cambias el prefijo, la ayuda y la bienvenida se actualizan solas
PREFIJO = "!"
P = PREFIJO


SOLO_STAFF = "Ese comando es solo para el staff. Buen intento, pero a este gato no se le engaña."
NO_EN_ESTA_COMUNIDAD = "Ese comando no está en esta comunidad. Mira lo que tengo aquí en !ayuda."
#cuando mencionan a Bigotes y le preguntan por el prefijo
PREFIJO_AQUI = "Aquí mis comandos empiezan por «{prefijo}». Prueba {prefijo}ayuda"
APAGADO = "El staff ha apagado ese comando en esta comunidad. Mira lo que hay en !ayuda."
APAGADO_CHAT = "En este chat ese comando está apagado: pruébalo en otro chat de la comunidad."


NOMBRE_POR_DEFECTO = "aventurero"


def nombre(nick: str | None) -> str:
    """El nick listo para ponerlo en un mensaje: en una línea, no muy largo, y con nombre si no tiene."""
    return limpiar_nick(nick) or NOMBRE_POR_DEFECTO
