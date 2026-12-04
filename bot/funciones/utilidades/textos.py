"""Utilidades de la comunidad: !afk, !tag, !cita y !sugerir."""

from bot.dibujo.estilo import VIÑETA, bloque, centrado, mencion, seccion
from bot.textos.base import P

VERSION_BIGOTES = "Estoy en la versión {version} de Bigotes."

#AFK
AFK_OK = "Hecho, {nombre}: si alguien te menciona, le diré que no estás. Vuelve cuando quieras."
AFK_AVISO = "{nombre} está AFK desde hace {hace}{motivo}. Le diré que le has buscado."


def afk_vuelta(nombre: str, hace: str, quienes: list[str]) -> str:
    if not quienes:
        return f"¡Bienvenido/a de vuelta, {nombre}! Estuviste fuera {hace} y nadie te buscó."
    return (f"¡Bienvenido/a de vuelta, {nombre}! Estuviste fuera {hace}. "
            f"Te buscaron: {', '.join(quienes)}.")


#tags
TAG_FORMATO = f"Así: {P}tag crear nombre texto, {P}tag borrar nombre, o {P}tags para verlos"
TAG_NOMBRE_MALO = ("Ese nombre no vale: de 2 a 20 letras, números o guiones, empezando por letra, "
                   "y que no sea un comando que ya tengo.")
TAG_NO_CREADO = "No he podido guardarlo: como mucho {maximo} tags y 1000 letras cada uno."
TAG_OK = f"Hecho: ahora {P}{{nombre}} responde con ese texto."
TAG_BORRADO = f"Hecho: {P}{{nombre}} ya no existe."
TAG_NO_EXISTE = f"No conozco ese tag. Mira la lista con {P}tags"


def lista_tags(nombres: list[str]) -> str:
    if not nombres:
        return f"Aún no hay tags. El staff los crea con {P}tag crear nombre texto"
    return bloque(
        seccion("Tags de la comunidad"),
        ", ".join(P + n for n in nombres),
    )


#citas
CITA_FORMATO = f"Responde a un mensaje con {P}cita para guardarlo, o escribe {P}cita para leer una"
CITA_NO_VALE = "Ese mensaje no lo puedo guardar (vacío, muy largo, mío o ya guardado)."
CITA_GUARDADA = "Cita #{numero} de {nombre} guardada para la posteridad. ᓚᘏᗢ"
CITA_BORRADA = "Hecho, cita borrada."
CITA_NO_EXISTE = "No hay ninguna cita con ese número."
CITAS_VACIO = f"Aún no hay citas. Responde a un mensaje memorable con {P}cita para guardarlo."


def cita(numero: int, texto: str, nombre: str) -> str:
    return bloque(
        f"[CI]«{texto}»",
        f"[C]— {nombre} · cita #{numero}",
    )


#sugerencias
SUGERIR_NO = (f"Escribe tu idea después del comando: {P}sugerir un evento de parkour. "
              "Como mucho {maximo} sugerencias pendientes por persona.")
SUGERIR_OK = "¡Gracias! Tu sugerencia #{numero} ha llegado al staff. Te avisaré cuando la miren."
SUGERENCIAS_AQUI = "Hecho: las sugerencias nuevas llegarán a este chat."
SUGERENCIAS_VACIO = "No hay sugerencias pendientes. ¡Todo al día!"
SUGERENCIA_FORMATO = f"Así: {P}sugerencia aceptar 3 una nota, o {P}sugerencia rechazar 3 una nota"
SUGERENCIA_NO_EXISTE = "No hay ninguna sugerencia pendiente con ese número."
SUGERENCIA_AVISADA = "Hecho, he avisado a quien hizo la sugerencia #{numero}."


def sugerencia_para_staff(numero: int, nombre: str, texto: str) -> str:
    return bloque(
        f"[B]◆ Sugerencia #{numero} de {nombre}",
        texto,
        f"[I]{P}sugerencia aceptar {numero} o {P}sugerencia rechazar {numero}, con una nota si queréis",
    )


def lista_sugerencias(filas: list[tuple[int, str, str]]) -> str:
    return bloque(
        seccion("Sugerencias pendientes"),
        *(f"{VIÑETA} #{n} {nombre}: {texto}" for n, nombre, texto in filas),
    )


def sugerencia_resuelta(numero: int, nombre: str, texto: str, aceptada: bool, nota: str) -> str:
    titulo = "¡Sugerencia aceptada!" if aceptada else "Sugerencia revisada"
    return bloque(
        f"[CB]୨ {titulo} ୧",
        centrado(f"{mencion(nombre)}, el staff ha mirado tu sugerencia #{numero}:"),
        f"[CI]«{texto}»",
        centrado("Respuesta: " + (nota or ("¡Adelante con ella!" if aceptada else "Esta vez no, ¡pero gracias!"))),
    )


#la IA (!bigotes y las menciones)
IA_USO = f"Pregúntame algo así: {P}bigotes cuéntame un dato curioso"
IA_APAGADA = f"Ahora mismo solo hablo con comandos, miau. El staff puede despertar mi IA con {P}config ia si."
IA_SIN_CLAVE = "Mi IA está encendida, pero aún no tiene su clave. Avísale a quien cuida de mí. ᓚᘏᗢ"
IA_LIMITE_PERSONA = "Por hoy ya me has hecho {limite} preguntas, {nombre}. ¡Mañana más, miau!"
IA_LIMITE_GLOBAL = "Hoy he hablado tanto que me he quedado sin maullidos. Vuelve mañana."
IA_SATURADA = "Estoy atendiendo a demasiados gatos a la vez. Prueba dentro de un minuto."
IA_FALLO = "Se me ha enredado el ovillo y no pude pensar la respuesta. Prueba más tarde."
IA_OLVIDADA = "Listo, ya no recuerdo nada de lo que hablamos en este chat. Miau."


#!ping y !uptime
def ping(milisegundos: int | None, despierto: str) -> str:
    if milisegundos is None:
        return f"¡Pong! Aunque AltAmino no me contesta ahora mismo. Llevo despierto {despierto}."
    return f"¡Pong! AltAmino me contesta en {milisegundos} ms. Llevo despierto {despierto}. ᓚᘏᗢ"


def uptime(despierto: str, comandos: int) -> str:
    return f"Llevo despierto {despierto} y he respondido {comandos} comandos desde entonces. Ni una siesta."


#!coas: quién manda en el chat
COAS_ERROR = "Ahora mismo no puedo mirar quién manda en este chat. Prueba en un rato."


def coas(anfitrion: str, coanfitriones: list[str]) -> str:
    return bloque(
        seccion("Quién manda en este chat"),
        f"{VIÑETA} Anfitrión: {anfitrion}",
        f"{VIÑETA} Coanfitriones: {', '.join(coanfitriones) if coanfitriones else 'ninguno'}",
    )


#!enlace: qué es un enlace de AltAmino
ENLACE_FORMATO = f"Pásame un enlace de AltAmino: {P}enlace y el enlace (de un blog, un chat, un perfil...)."
ENLACE_NO_SE = "No entiendo ese enlace. Cópialo con el botón Compartir de la app."
ENLACE_OTRA_COMUNIDAD = "Ese enlace es de otra comunidad (la {comunidad}). De allí no sé más."
ENLACE_COMUNIDAD = "Es el enlace de otra comunidad de AltAmino (la {comunidad})."
ENLACE_ESTA_COMUNIDAD = "Es el enlace de esta comunidad. ¡Compártelo y que venga más gente!"


def enlace(que: str, nombre: str | None, de: str | None = None) -> str:
    """!enlace: «Es un blog: «Título», de Steve.»"""
    texto = f"Es {que}"
    if nombre:
        texto += f": «{nombre}»"
    if de:
        texto += f", de {de}"
    return texto + "."
