"""Moderación: el chat del staff (!modlog), reportes, avisos del automod, anti-raid, historial
y las listas de palabras y enlaces."""

from bot.dibujo.estilo import VIÑETA, bloque, seccion
from bot.textos.base import P

#el chat del staff
MODLOG_PUESTO = ("Hecho: los reportes, los avisos del automod y el anti-raid llegarán a este chat. "
                 "Mejor que sea un chat solo del staff.")
MODLOG_QUITADO = "Hecho: ya no mando los avisos de moderación a ningún chat."
MODLOG_ACTUAL = f"Los avisos de moderación llegan a «{{titulo}}». {P}modlog aquí lo cambia a este chat; {P}modlog no lo quita."
MODLOG_NINGUNO = f"Aún no hay chat para los avisos de moderación. Escribe {P}modlog aquí en el chat del staff."

#reportes
REPORTAR_FORMATO = (f"Para reportar, responde al mensaje con {P}reportar y el motivo. Solo lo verá el staff, "
                    "no la persona reportada.")
REPORTAR_A_TI = "No puedes reportarte a ti mismo. ¡Los gatos también tienen sus días!"
REPORTAR_A_BIGOTES = "¿Reportarme a mí? Si hice algo mal, cuéntaselo al staff directamente. ᓚᘏᗢ"
REPORTAR_OK = "Gracias por avisar. He pasado el reporte al staff; ellos lo revisarán. ᓚᘏᗢ"
REPORTAR_SIN_MODLOG = ("Lo he apuntado, pero el staff aún no ha elegido dónde recibir los reportes. "
                       f"Pueden verlo con {P}reportes.")
MOTIVO_SIN_DECIR = "sin motivo"


def aviso_reporte(numero: int, quien: str, a_quien: str, chat: str, motivo: str, texto: str | None) -> str:
    return bloque(
        f"[B]✦ ʀᴇᴘᴏʀᴛᴇ #{numero}",
        f"{VIÑETA} De: {quien}",
        f"{VIÑETA} Sobre: {a_quien}",
        f"{VIÑETA} En: {chat}",
        f"{VIÑETA} Motivo: {motivo}",
        *([f"[I]Mensaje: «{_corto(texto)}»"] if texto else []),
        f"[I]{P}historial {a_quien} para ver lo que tiene apuntado.",
    )


#automod
NOMBRES_FILTRO = {
    "palabras": "palabra prohibida",
    "enlaces": "enlace no permitido",
    "flood": "flood",
    "menciones": "menciones masivas",
    "mayusculas": "todo en mayúsculas",
}
#lo que se le recuerda a quien escribió (si está encendido automod-recordar)
RECORDATORIOS = {
    "palabras": "{nombre}, cuida el vocabulario, por favor. ᓚᘏᗢ",
    "enlaces": "{nombre}, ese enlace no está permitido aquí. Si es importante, pregúntale al staff.",
    "flood": "{nombre}, más despacio, que no me da tiempo a leerte. ¡Sin spam, por favor!",
    "menciones": "{nombre}, no menciones a tanta gente a la vez, por favor.",
    "mayusculas": "{nombre}, no hace falta gritar: sin tantas mayúsculas, por favor. ᓚᘏᗢ",
}


def aviso_automod(nombre: str, chat: str, faltas: list[tuple[str, str]], texto: str | None) -> str:
    """faltas: (filtro, detalle)."""
    return bloque(
        "[B]✦ ᴀᴜᴛᴏᴍᴏᴅ",
        f"{VIÑETA} Quién: {nombre}",
        f"{VIÑETA} En: {chat}",
        *[f"{VIÑETA} {NOMBRES_FILTRO.get(f, f).capitalize()}{f': {d}' if d else ''}" for f, d in faltas],
        *([f"[I]Mensaje: «{_corto(texto)}»"] if texto else []),
    )


def aviso_raid(cuantos: int, minutos: int) -> str:
    return bloque(
        "[B]✦ ᴀɴᴛɪ-ʀᴀɪᴅ",
        f"{VIÑETA} Han entrado {cuantos} personas nuevas en {minutos} minutos.",
        "[I]Puede ser normal (un evento, un anuncio), pero conviene echar un ojo a los chats.",
    )


#historial y reportes
NOMBRES_TIPO = {"reporte": "Reportes", "automod": "Avisos del automod", "raid": "Anti-raid"}
HISTORIAL_FORMATO = f"Así: {P}historial @alguien (o su nick)."
HISTORIAL_VACIO = "{nombre} no tiene nada apuntado. ¡Expediente limpio! ᓚᘏᗢ"
REPORTES_VACIO = "No hay reportes. ¡Todo tranquilo por aquí!"


def historial(nombre: str, cuentas: dict[str, int], filas: list[tuple[str, str, str]]) -> str:
    """filas: (fecha, tipo, detalle), de lo más nuevo a lo más antiguo."""
    return bloque(
        seccion(f"Historial de {nombre}"),
        *[f"{VIÑETA} {NOMBRES_TIPO.get(t, t.capitalize())}: {n}" for t, n in sorted(cuentas.items())],
        "",
        seccion("Lo último"),
        *[f"{VIÑETA} {fecha} · {NOMBRES_TIPO.get(tipo, tipo)}: {detalle}" for fecha, tipo, detalle in filas],
    )


def lista_reportes(filas: list[tuple[int, str, str, str, str]]) -> str:
    """filas: (número, fecha, quién, sobre quién, motivo)."""
    return bloque(
        seccion("Últimos reportes"),
        *[f"{VIÑETA} #{n} · {fecha} · {quien} sobre {a_quien}: {motivo}" for n, fecha, quien, a_quien, motivo in filas],
    )


#palabras prohibidas
FILTRO_FORMATO = (f"Así: {P}filtro añadir palabra, {P}filtro quitar palabra o {P}filtro (la lista). Vale una "
                  "frase entera. Mejor úsalo en el chat del staff, que la lista se ve.")
FILTRO_ANADIDA = f"Hecho: «{{palabra}}» queda prohibida. Ojo: el automod tiene que estar encendido ({P}config automod si)."
FILTRO_YA = "«{palabra}» ya estaba en la lista."
FILTRO_QUITADA = "Hecho: «{palabra}» ya no está prohibida."
FILTRO_NO_ESTA = "«{palabra}» no estaba en la lista."
FILTRO_VACIO = f"No hay palabras prohibidas. Añade alguna con {P}filtro añadir palabra."


def lista_filtro(palabras: list[str]) -> str:
    return bloque(seccion("Palabras prohibidas"), ", ".join(palabras))


#enlaces permitidos
ENLACES_FORMATO = (f"Así: {P}enlaces permitir youtube.com, {P}enlaces quitar youtube.com o {P}enlaces (la "
                   "lista).")
ENLACES_NO_ES_SITIO = "Eso no parece un sitio. Escríbelo así: youtube.com"
ENLACES_PERMITIDO = "Hecho: ya se puede enlazar a {sitio} (y a sus subdominios)."
ENLACES_YA = "{sitio} ya estaba permitido."
ENLACES_QUITADO = "Hecho: {sitio} ya no está permitido."
ENLACES_NO_ESTA = "{sitio} no estaba en la lista (los de siempre no se pueden quitar)."


def lista_enlaces(siempre: list[str], permitidos: list[str]) -> str:
    return bloque(
        seccion("Enlaces permitidos"),
        f"{VIÑETA} Siempre: {', '.join(siempre)}",
        f"{VIÑETA} Añadidos: {', '.join(permitidos) if permitidos else 'ninguno'}",
        f"[I]El resto avisa al staff si están encendidos {P}config automod y automod-enlaces.",
    )


def _corto(texto: str, largo: int = 200) -> str:
    texto = " ".join((texto or "").split())
    return texto if len(texto) <= largo else texto[:largo].rstrip() + "…"
