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


def _cambio(porcentaje: int | None) -> str:
    if porcentaje is None:
        return ""
    return f" ({'+' if porcentaje >= 0 else ''}{porcentaje} % que la semana pasada)"


def estadisticas(mensajes: str, cambio_mensajes: int | None, personas: str, cambio_personas: int | None,
                 nuevos: str, hora_punta: int | None, activos: list[tuple[str, str]], esmeraldas: str,
                 jefes_vencidos: int, jefes_escapados: int, mobs: str, clanes: int) -> str:
    return bloque(
        encabezado("Estadísticas", "de esta semana"),
        seccion("Actividad"),
        f"{VIÑETA} Mensajes: {mensajes}{_cambio(cambio_mensajes)}",
        f"{VIÑETA} Personas que han escrito: {personas}{_cambio(cambio_personas)}",
        f"{VIÑETA} Miembros nuevos: {nuevos}",
        *([f"{VIÑETA} Hora con más gente: de {hora_punta}:00 a {(hora_punta + 1) % 24}:00"]
          if hora_punta is not None else []),
        *([f"{VIÑETA} Los más activos: " + ", ".join(f"{n} ({m})" for n, m in activos)] if activos else []),
        "",
        seccion("Juegos y economía"),
        f"{VIÑETA} Esmeraldas en la comunidad: {esmeraldas}",
        f"{VIÑETA} Jefes esta semana: {jefes_vencidos} vencidos, {jefes_escapados} escapados",
        f"{VIÑETA} Mobs en las colecciones: {mobs}",
        f"{VIÑETA} Clanes: {clanes}",
    )


MONEDAS_ERROR = "Ahora mismo no puedo mirar mi monedero. Prueba en un rato."


def monedas_bigotes(total: str, loteria: float | None) -> str:
    """!monedas: el saldo de Bigotes y lo que le tocó hoy en la lotería del check-in."""
    if loteria is None:
        hoy = "Hoy aún no he jugado la lotería del check-in (o no me dijeron el premio)."
    elif loteria:
        hoy = f"Hoy la lotería del check-in me dio {loteria:g} monedas."
    else:
        hoy = "Hoy la lotería del check-in no me dio nada. ¡Mañana más!"
    return bloque(
        seccion("Monedero de Bigotes"),
        f"{VIÑETA} Monedas: {total}",
        f"{VIÑETA} {hoy}",
        "[I]Juego la lotería una vez al día, después del check-in, como cualquier miembro.",
    )


#!chats: dónde está Bigotes y salir de los chats parados
CHATS_ERROR = "Ahora mismo no puedo mirar mis chats. Prueba en un rato."
CHATS_FORMATO = f"Así: {P}chats limpiar 30 (los días sin mensajes; como mínimo 7)."


def _dias(d: float) -> str:
    n = int(d)
    return "hoy" if n == 0 else f"{n} día" if n == 1 else f"{n} días"


def lista_chats(con_limite: int, maximo: int, privados: int, parados: list[tuple[str, float]]) -> str:
    """!chats: cuántos chats tiene Bigotes y los más parados (título, días sin mensajes)."""
    return bloque(
        seccion("Mis chats"),
        f"{VIÑETA} Públicos y de grupo: {con_limite} de {maximo}",
        f"{VIÑETA} Privados: {privados} (no cuentan)",
        *([""] + [seccion("Los más parados")] + [f"{VIÑETA} {t} · {_dias(d)}" for t, d in parados]
          if parados else []),
        "",
        f"[I]{P}chats limpiar 30 me saca de los que lleven 30 días sin mensajes (nunca de este "
        "ni de los que tienen algo puesto con «aquí»).",
    )


def chats_limpiados(dias: int, titulos: list[str]) -> str:
    if not titulos:
        return f"No hay chats sin mensajes desde hace {dias} días o más. ¡Todos tienen vida!"
    return bloque(
        f"[B]Me he ido de {len(titulos)} {'chat' if len(titulos) == 1 else 'chats'} sin mensajes desde hace "
        f"{dias} días o más:",
        *[f"{VIÑETA} {t}" for t in titulos],
    )
