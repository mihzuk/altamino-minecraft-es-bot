"""Consejos, dado, creeper, trivia, 8ball, ruleta, ship y estado de servidores."""

from bot import datos
from bot.dibujo.estilo import (
    VIÑETA,
    bloque,
    centrado,
    cierre,
    encabezado,
    lista,
    seccion,
)
from bot.textos.base import P

#el consejo elegido se pone debajo de este título
TITULO_CONSEJO = seccion("Consejo de Bigotes")

#los consejos están en el consejos.json de cada tema
CONSEJOS = datos.cargar("consejos")["consejos"]

DADO = "Empujo el dado con la patita y... ¡te salió un {numero}!"

CREEPER = "¿Un creeper? ¡Fffff! Conmigo cerca no se atreve a acercarse. ¡Miau!"

#{nombre} se cambia por el nick de quien entra


#trivia de Minecraft
TRIVIA_EN_MARCHA = "Ya hay una pregunta en marcha en este chat. ¡Responde esa primero!"


def trivia_pregunta(pregunta: str, opciones: list[tuple[str, str]], segundos: int, tema: str) -> str:
    titulo = "Trivia general" if tema.casefold() == "genérico" else f"Trivia de {tema}"
    return bloque(
        encabezado(titulo, "responde con la letra o con la respuesta"),
        "",
        "[B]" + pregunta,
        *(f"{VIÑETA} {letra}) {texto}" for letra, texto in opciones),
        "",
        centrado(f"Hay {segundos} segundos para responder. Solo vale el primer intento de cada uno"),
    )


#{nombre}, {letra}, {respuesta} y {total} se rellenan al acertar
TRIVIA_ACIERTO = bloque(
    "[CB]୨ ¡{nombre} ha acertado! ୧",
    centrado("Era la {letra}) {respuesta}"),
    centrado("Lleva {total} aciertos en la trivia"),
    cierre(),
)

#cuando alguien falla; solo cuenta su primer intento, así que no puede volver a probar
TRIVIA_FALLO = "Esa no es, {nombre}. Solo valía tu primer intento, ¡suerte en la próxima!"

TRIVIA_TIEMPO = bloque(
    "[CB]୨ ¡Se acabó el tiempo! ୧",
    centrado("La respuesta era la {letra}) {respuesta}"),
    cierre("a la próxima será"),
)


#juegos rápidos
BOLA_FORMATO = f"Hazme una pregunta: {P}8ball ¿Encontraré diamantes hoy?"


def bola_magica(pregunta: str, respuesta: str) -> str:
    return bloque(
        "[CB]୨ ʟᴀ ʙᴏʟᴀ ᴍᴀɢɪᴄᴀ ୧",
        "[CI]" + pregunta,
        "",
        centrado(respuesta),
    )


def ruleta(nombre: str, premio: str) -> str:
    return bloque(
        "[CB]୨ ʀᴜʟᴇᴛᴀ ᴅᴇ ʙɪɢᴏᴛᴇꜱ ୧",
        centrado(f"{nombre} gira la ruleta y le toca..."),
        "[CB]" + premio,
    )


SHIP_FORMATO = f"Menciona a dos personas ({P}ship @a @b) o a una para mirarla contigo."
SHIP_MISMO = "Quererse a uno mismo está muy bien, pero para el ship hacen falta dos."
SHIP_BIGOTES = "Con Bigotes cualquiera hace buena pareja. Es un hecho científico"
PIE_SHIP = "[C]୨ {a} + {b}: {porcentaje}% ୧"


def ship(a: str, b: str, porcentaje: int, barra: str, pareja: str, frase: str) -> str:
    return bloque(
        encabezado(f"{a} + {b}", pareja),
        "",
        f"[CB]{porcentaje}%",
        centrado(barra),
        centrado(frase),
    )


#servicios de fuera
SERVER_FORMATO = f"Dime la dirección del servidor: {P}server mc.ejemplo.com"
SERVER_ERROR = "No he podido preguntar por ese servidor ahora mismo. Prueba en un rato."
SERVER_APAGADO = "El servidor {direccion} está apagado o no responde. Igual está durmiendo la siesta."


def servidor(direccion: str, filas: list[tuple[str, str]]) -> str:
    return bloque(
        seccion("Servidor de Minecraft"),
        f"[B]{direccion} ● encendido",
        lista(filas, etiquetas_versalitas=True),
    )


#la wiki
WIKI_FORMATO = f"Dime qué busco: {P}wiki portal del nether"
WIKI_ERROR = "La wiki no me contesta ahora mismo. Prueba en un rato."
WIKI_NADA = "No encontré nada sobre \"{termino}\" en la wiki. Prueba con otras palabras."


def articulo_wiki(titulo: str, resumen: str, enlace: str) -> str:
    return bloque(
        seccion(titulo),
        resumen or "Este artículo no tiene resumen, pero puedes leerlo entero en la wiki.",
        "",
        f"[I]Más en la wiki: {enlace}",
        "[CI]Texto de Minecraft Wiki en español (CC BY-NC-SA 3.0)",
    )


#coordenadas del Nether
NETHER_FORMATO = (f"Dame las coordenadas de la Superficie: {P}nether 800 64 -240 (o sin altura: {P}nether 800 -240). "
                  f"Para el camino contrario, {P}superficie.")
SUPERFICIE_FORMATO = (f"Dame las coordenadas del Nether: {P}superficie 100 64 -30 (o sin altura: "
                      f"{P}superficie 100 -30). Para el camino contrario, {P}nether.")


def coordenadas_convertidas(hacia_nether: bool, origen: tuple, destino: tuple) -> str:
    def escribir(x, y, z):
        return f"X {x} · Y {y} · Z {z}" if y is not None else f"X {x} · Z {z}"
    de, a = ("Superficie", "Nether") if hacia_nether else ("Nether", "Superficie")
    return bloque(
        seccion("Coordenadas"),
        f"[B]{de}: {escribir(*origen)}",
        f"[B]{a}: {escribir(*destino)}",
        "",
        "[I]Construye el portal ahí y quedarán enlazados. En el Nether, cada bloque son 8 de la Superficie.",
    )
TRIVIA_CATEGORIAS = f"No conozco esa categoría. Prueba con: {{categorias}}. O {P}trivia sola para cualquiera."


#palabra encadenada
ENCADENADA_REPETIDA = "Esa palabra ya ha salido. ¡Otra!"
ENCADENADA_MISMO = "No vale jugar dos veces seguidas. Deja que conteste otra persona."


def encadenada_inicio(palabra: str, letra: str) -> str:
    return bloque(
        "[CB]୨ ᴘᴀʟᴀʙʀᴀ ᴇɴᴄᴀᴅᴇɴᴀᴅᴀ ୧",
        centrado(f"Empiezo yo: {palabra.upper()}"),
        centrado(f"La siguiente empieza por «{letra.upper()}». Sin repetir y sin jugar dos veces seguidas."),
        "[CI]Si pasa un minuto sin palabra, gana el último que acertó",
    )


def encadenada_turno(palabra: str, letra: str, nombre_de: str | None) -> str:
    quien = f"{nombre_de}: " if nombre_de else ""
    return centrado(f"{quien}{palabra.upper()} → ahora por «{letra.upper()}»")


def encadenada_final(ganador: str | None, palabras: int) -> str:
    if not ganador:
        return centrado("Nadie siguió la cadena... ¡otra vez será!")
    return bloque(
        "[CB]୨ ᴘᴀʟᴀʙʀᴀ ᴇɴᴄᴀᴅᴇɴᴀᴅᴀ ୧",
        centrado(f"Se acabó el tiempo: ¡gana {ganador}! Cadena de {palabras} palabras."),
    )
