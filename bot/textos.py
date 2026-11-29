"""Textos que envía el bot. Edítalos aquí sin tocar la lógica."""

#si cambias el prefijo, la ayuda y la bienvenida se actualizan solas
PREFIJO = "!"
P = PREFIJO

AYUDA = (
    "Comandos disponibles:\n"
    f"{P}ayuda: muestra esta lista\n"
    f"{P}reglas: las reglas de la comunidad\n"
    f"{P}consejo: un consejo aleatorio de Minecraft\n"
    f"{P}dado: tira un dado del 1 al 6\n"
    f"{P}creeper: ...ssssss"
)

REGLAS = (
    "Reglas de la comunidad:\n"
    "1. Respeta a todos los miembros.\n"
    "2. Nada de spam ni publicidad.\n"
    "3. Publica contenido relacionado con Minecraft.\n"
    "4. Si tienes dudas, pregunta a un líder o curador."
)

CONSEJOS = [
    "Nunca caves hacia abajo en línea recta, podrías caer en lava.",
    "Lleva siempre un cubo de agua: te salva de caídas y de la lava.",
    "Duerme en una cama para saltarte la noche y fijar tu punto de reaparición.",
    "Los diamantes son más comunes cerca de la capa Y=-59.",
    "Pon antorchas en las cuevas para que no aparezcan monstruos.",
    "Un escudo bloquea las explosiones de los creepers.",
]

DADO = "Te salió un {numero}"

CREEPER = "¡Aw man!"

#{nombre} se cambia por el nick de quien entra
BIENVENIDA = "¡Bienvenido/a al chat, {nombre}! Escribe " + P + "ayuda para ver lo que puedo hacer."

NOMBRE_POR_DEFECTO = "explorador"
