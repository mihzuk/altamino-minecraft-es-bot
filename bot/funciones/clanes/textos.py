"""Clanes: !clan y !clanes."""

from bot.dibujo.estilo import VIÑETA, bloque, centrado, encabezado
from bot.textos.base import P

ETIQUETA_CLAN = "Clan"
MEDALLAS_CLAN = ("🥇", "🥈", "🥉")


def ficha_clan(nombre: str, lider: str, nivel: int, banco: str, falta: str | None, miembros: int, plazas: int,
               filas: list[tuple[str, str, bool]], puntos: str, puesto: int | None) -> str:
    """filas: (nombre, lo que ha donado, si es el jefe)."""
    return bloque(
        encabezado(f"Clan {nombre}", f"nivel {nivel} · jefe: {lider}"),
        centrado(f"Banco: {banco} esmeraldas" + (f" · faltan {falta} para subir de nivel" if falta else "")),
        centrado(f"Miembros: {miembros} de {plazas}"),
        centrado(f"Esta temporada: {puntos} puntos" + (f" · puesto {puesto}" if puesto else "")),
        "",
        *(f"{VIÑETA} {n}{' (jefe)' if jefe else ''} — ha donado {d}" for n, d, jefe in filas),
        "",
        centrado(f"{P}clan donar 100 · {P}clan invitar @alguien · {P}clan salir · {P}clanes"),
    )


def clasificacion_clanes(temporada: str, clanes: list[tuple[str, int, str]], premio: str) -> str:
    """clanes: (nombre, nivel, puntos de la temporada)."""
    return bloque(
        encabezado("Clanes", f"temporada de {temporada}"),
        *(f"{MEDALLAS_CLAN[i] if i < 3 else VIÑETA} {n} (nivel {lv}) — {p} puntos" for i, (n, lv, p) in enumerate(clanes)),
        "",
        centrado(f"Al acabar la temporada, cada miembro del mejor clan gana {premio} esmeraldas"),
    )


CLAN_SIN = (f"No tienes clan. Crea uno con {P}clan crear Nombre ({{precio}} esmeraldas) o pide a un jefe "
            f"que te invite. Mira los que hay en {P}clanes.")
CLAN_OTRO_SIN = "{nombre} no está en ningún clan."
CLANES_VACIO = f"Aún no hay clanes. ¡Funda el primero con {P}clan crear Nombre ({{precio}} esmeraldas)!"
CLAN_CREADO = f"¡Nace el clan {{nombre}}! Pagas {{precio}} esmeraldas y eres su jefe. Invita con {P}clan invitar @alguien."
CLAN_NO_CREADO = {
    "nombre": f"El nombre tiene que tener entre {{minimo}} y {{maximo}} letras: {P}clan crear Los Creepers",
    "repetido": "Ya hay un clan que se llama {nombre}. Elige otro nombre.",
    "ya_tiene": f"Ya estás en un clan. Para fundar otro, primero {P}clan salir.",
    "pobre": "Fundar un clan cuesta {precio} esmeraldas y tienes {tienes}.",
}
CLAN_SOLO_JEFE = "Eso solo lo puede hacer el jefe del clan."
CLAN_INVITAR_FORMATO = f"Así: {P}clan invitar @alguien"
CLAN_EXPULSAR_FORMATO = f"Así: {P}clan expulsar @alguien"
CLAN_YA_TIENE_OTRO = "{nombre} ya está en un clan."
CLAN_YA_TIENES = f"Ya estás en un clan. Si quieres cambiar, primero {P}clan salir."
CLAN_LLENO = "El clan está lleno ({plazas} plazas). Subid de nivel donando al banco para tener más."
CLAN_INVITACION = (f"{{de}} invita a {{para}} al clan {{clan}}. Tienes {{minutos}} minutos para {P}aceptar o "
                   f"{P}rechazar.")
CLAN_INVITACION_NO = "{nombre} no quiere unirse a {clan} por ahora."
CLAN_BIENVENIDA = "¡{nombre} se une al clan {clan}! Bienvenido/a a la aldea."
CLAN_SALIDA = "Te vas del clan {clan}. ¡Suerte en tus aventuras!"
CLAN_NUEVO_JEFE = "Te vas del clan {clan}. Ahora su jefe es {jefe}."
CLAN_DISUELTO = "Eras el último miembro: el clan {clan} desaparece."
CLAN_NO_ES_DEL_CLAN = "Esa persona no es de tu clan (y el jefe no se puede echar a sí mismo)."
CLAN_EXPULSADO = "{nombre} ya no es del clan {clan}."
CLAN_DONAR_FORMATO = f"Así: {P}clan donar 100. Lo donado no se puede sacar: sube el nivel del clan."
CLAN_DONADO = "{nombre} dona {cantidad} esmeraldas al clan {clan}. El banco tiene {banco}."
CLAN_SUBE = "[CB]¡El clan {clan} sube a nivel {nivel}! Ahora caben {plazas} miembros."
CLAN_GANADOR = ("[CB]⚑ ¡{clan} es el mejor clan de la temporada de {temporada}! ⚑\n"
                "[C]Cada miembro gana {premio} esmeraldas: {miembros}")
