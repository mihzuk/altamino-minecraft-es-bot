"""Textos que envía el bot. Edítalos aquí sin tocar la lógica."""

#el bot habla como Bigotes: un gato guardián, algo presumido, que espanta a los creepers
NOMBRE_BOT = "Bigotes"

#si cambias el prefijo, la ayuda y la bienvenida se actualizan solas
PREFIJO = "!"
P = PREFIJO

AYUDA = (
    f"¡Miau! Soy {NOMBRE_BOT}, el gato guardián de la comunidad. Esto es lo que sé hacer:\n"
    f"{P}ayuda: esta lista\n"
    f"{P}reglas: las reglas de la comunidad\n"
    f"{P}consejo: un consejo de Minecraft\n"
    f"{P}dado: tiro un dado con la patita\n"
    f"{P}creeper: llama a un creeper (tranquilo, yo te protejo)"
)

REGLAS = (
    "Las reglas de la casa, que yo vigilo desde el tejado:\n"
    "1. Respeta a todos los miembros.\n"
    "2. Nada de spam ni publicidad.\n"
    "3. Publica contenido relacionado con Minecraft.\n"
    "4. Si tienes dudas, pregunta a un líder o curador."
)

CONSEJOS = [
    "Nunca caves hacia abajo en línea recta, podrías caer en lava. Los gatos caemos de pie, tú no.",
    "Lleva siempre un cubo de agua: te salva de caídas y de la lava.",
    "Duerme en una cama para saltarte la noche y fijar tu punto de reaparición. Yo duermo en la tuya.",
    "¿Buscas diamantes? Baja cerca de la capa Y=-59, ahí es donde más salen.",
    "Pon antorchas en las cuevas para que no aparezcan monstruos.",
    "Ten un gato en casa: los creepers huyen de nosotros. De nada.",
]

DADO = "Empujo el dado con la patita y... ¡te salió un {numero}!"

CREEPER = "¿Un creeper? ¡Fffff! Conmigo cerca no se atreve a acercarse. ¡Miau!"

#{nombre} se cambia por el nick de quien entra
BIENVENIDA = (
    "¡Miau! Bienvenido/a, {nombre}. Soy " + NOMBRE_BOT + ", el gato guardián de la comunidad. "
    "Escribe " + P + "ayuda para ver lo que sé hacer."
)

NOMBRE_POR_DEFECTO = "aventurero"
