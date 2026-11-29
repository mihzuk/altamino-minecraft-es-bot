"""Textos que envía el bot. Edítalos aquí sin tocar la lógica.

Los mensajes largos usan las piezas de bot/estilo.py para que todos se vean igual.
"""

from bot.estilo import SEPARADOR, bloque, centrado, cierre, encabezado, lista, seccion

#el bot habla como Bigotes: un gato guardián, algo presumido, que espanta a los creepers
NOMBRE_BOT = "Bigotes"

#si cambias el prefijo, la ayuda y la bienvenida se actualizan solas
PREFIJO = "!"
P = PREFIJO

#la ayuda va en dos partes para que la del staff se pueda meter antes del cierre
AYUDA_CUERPO = bloque(
    encabezado(NOMBRE_BOT, "el gato guardián de la comunidad"),
    "",
    lista([
        (f"{P}ayuda", "esta lista"),
        (f"{P}reglas", "las reglas de la comunidad"),
        (f"{P}consejo", "un consejo de Minecraft"),
        (f"{P}dado", "tiro un dado con la patita"),
        (f"{P}creeper", "llama a un creeper (yo te protejo)"),
        (f"{P}perfil", "tu ficha, o la de otro si lo mencionas"),
    ]),
)
AYUDA_CIERRE = bloque("", SEPARADOR, cierre())
AYUDA = bloque(AYUDA_CUERPO, AYUDA_CIERRE)

#solo lo ven los líderes y curadores al pedir la ayuda, debajo de la normal
AYUDA_STAFF = bloque(
    "",
    seccion("Para el staff"),
    lista([
        (f"{P}estado", "cómo estoy funcionando"),
    ]),
)

SOLO_STAFF = "Ese comando es solo para el staff. Buen intento, pero a este gato no se le engaña."

#las filas de la ficha cambian según lo que se sepa de la persona
PERFIL_ENCABEZADO = encabezado("Ficha de {nombre}", "según mis bigotes")
ETIQUETA_NIVEL = "Nivel"
ETIQUETA_REPUTACION = "Reputación"
ETIQUETA_MENSAJES = "Mensajes"
ETIQUETA_DESDE = "Le conozco desde"


def perfil(nombre: str, filas: list[tuple[str, str]]) -> str:
    return bloque(
        PERFIL_ENCABEZADO.format(nombre=nombre),
        "",
        lista(filas, etiquetas_versalitas=True),
    )


#cuando Bigotes ve que alguien ha subido de nivel en AltAmino
SUBIDA_NIVEL = bloque(
    "[CB]✦ ¡{nombre} ha subido al nivel {nivel}! ✦",
    centrado("¡Enhorabuena! Sigue así y llegarás lejos"),
    cierre(),
)

#easter egg: cuando piden el perfil del propio bot
PERFIL_YO = bloque(
    encabezado("¡Oye, pero ese soy yo!", "bueno, ahí va mi ficha"),
    "",
    lista([
        ("Vidas", "9 (de momento)"),
        ("Creepers que han pasado", "0"),
        ("Siestas al día", "todas las que puedo"),
    ], etiquetas_versalitas=True),
    "",
    cierre(),
)

PERFIL_DESCONOCIDO = "Mmm, a esa persona todavía no la he olido por aquí. Que escriba algo y la apunto."

ESTADO = bloque(
    encabezado("Informe del gato guardián"),
    "",
    lista([
        ("Despierto desde hace", "{tiempo}"),
        ("Comandos respondidos", "{comandos}"),
        ("Miembros que conozco", "{usuarios}"),
    ], etiquetas_versalitas=True),
)

REGLAS = bloque(
    encabezado("Reglas de la casa", "las vigilo desde el tejado"),
    "",
    "1. Respeta a todos los miembros.",
    "2. Nada de spam ni publicidad.",
    "3. Publica contenido relacionado con Minecraft.",
    "4. Si tienes dudas, pregunta a un líder o curador.",
    "",
    SEPARADOR,
)

#el consejo elegido se pone debajo de este título
TITULO_CONSEJO = seccion("Consejo de Bigotes")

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
BIENVENIDA = bloque(
    encabezado("¡Bienvenido/a, {nombre}!", "soy " + NOMBRE_BOT + ", el gato guardián de la comunidad"),
    "",
    centrado("Escribe " + P + "ayuda para ver lo que sé hacer"),
    "",
    cierre(),
)

NOMBRE_POR_DEFECTO = "aventurero"
