"""Herramientas del staff: estado, borrados, novedades, mantenimiento y !config."""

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

ESTADO = bloque(
    encabezado("Informe del gato guardián"),
    "",
    lista([
        ("Despierto desde hace", "{tiempo}"),
        ("Comandos respondidos", "{comandos}"),
        ("Miembros que conozco", "{usuarios}"),
    ], etiquetas_versalitas=True),
)


#mensajes borrados (solo para el staff)
BORRADOS_VACIO = "No he visto borrar ningún mensaje en este chat en la última hora."
#se añade al autor cuando el mensaje lo quitó el staff o AltAmino, no su autor
MARCA_MODERACION = " (quitado por moderación)"


def borrados(cantidad: int, filas: list[tuple[str, str]]) -> str:
    return bloque(
        encabezado("Mensajes borrados", f"los últimos {cantidad} de este chat"),
        "",
        lista(filas),
    )


NOVEDADES_FORMATO = (f"Con {P}novedades aquí aviso en este chat cuando sale una versión nueva "
                     f"de Minecraft. {P}novedades no lo quita.")
NOVEDADES_OK = "Hecho: avisaré aquí cuando salga una versión o snapshot nueva de Minecraft."
NOVEDADES_QUITADAS = "Hecho: ya no aviso de las versiones nuevas."
NOVEDADES_AQUI = f"Ya aviso aquí de las versiones nuevas. Para quitarlo: {P}novedades no"


def version_nueva(tipo: str, version: str) -> str:
    if tipo == "estable":
        titulo, detalle = "¡Nueva versión de Minecraft!", "ya se puede jugar"
    else:
        titulo, detalle = "Nueva snapshot de Minecraft", "versión de prueba, para curiosos"
    return bloque(
        encabezado(titulo, detalle),
        "",
        f"[CB]{version}",
        cierre(),
    )


#mantenimiento
MOTIVO_POR_DEFECTO = "unos ajustes"
MANTENIMIENTO_ERROR = "No he podido prepararlo todo para el mantenimiento. Sigo encendido."
MANTENIMIENTO_OK = "Avisado en {chats} chats. Me apago en unos segundos."
#va delante de la biografía mientras dura
BIOGRAFIA_MANTENIMIENTO = "[En mantenimiento: {motivo}. Vuelvo pronto]\n\n"
VUELTA_MANTENIMIENTO = bloque(
    "[CB]✦ ¡He vuelto! ✦",
    centrado("Ya terminó el mantenimiento. Escribe " + P + "ayuda para ver lo que sé hacer"),
)


def mantenimiento(motivo: str) -> str:
    return bloque(
        "[CB]✦ ᴍᴀɴᴛᴇɴɪᴍɪᴇɴᴛᴏ ✦",
        centrado(f"Me voy a echar una siesta de mantenimiento: {motivo}"),
        centrado("Volveré pronto. Mientras tanto, no respondo a los comandos"),
    )


#!config
CONFIG_ERROR = "Ahora mismo no puedo cambiar los ajustes."
CONFIG_NO_EXISTE = f"No conozco el ajuste «{{clave}}». Mira la lista con {P}config"
CONFIG_UNO = "{clave}: {valor}\n{descripcion}"
CONFIG_OK = "Hecho: {clave} ahora vale {valor}."
CONFIG_VALOR_MALO = "Ese valor no sirve para {clave}: tiene que ser {tipo}."
CONFIG_TIPOS = {
    "si-no": "si o no",
    "numero": "un número de 0 a 600",
    "enlace": "un enlace que empiece por https://",
    "zona": "una zona horaria como America/Bogota o Europe/Madrid",
    "texto": "un nombre sin espacios (letras, números, puntos o guiones)",
}


def config_lista(filas: list[tuple[str, str, str]]) -> str:
    """(clave, valor, descripción) de cada ajuste."""
    return bloque(
        seccion("Ajustes de Bigotes"),
        *(f"{VIÑETA} {clave}: {valor}\n[I]   {descripcion}" for clave, valor, descripcion in filas),
        "",
        f"Cambia uno con {P}config y su nombre: {P}config despedida si",
    )
