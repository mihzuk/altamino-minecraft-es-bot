"""Temporadas: !temporada, los premios del pase y el podio de cada mes."""

from bot.dibujo.estilo import VIÑETA, bloque, centrado, encabezado
from bot.textos.base import P

#cómo se explica cada motivo de puntos
MOTIVOS = {
    "trivia": "acertar la trivia",
    "jefe": "vencer a un jefe",
    "mob_nuevo": "encontrar un mob nuevo",
    "mision": "completar una misión",
    "cosecha": "cosechar una parcela",
    "gatito": "cuidar a Bigotes",
    "reto": "ganar el reto de construcción",
    "adivina": "adivinar el mob",
}
MEDALLAS = ("🥇", "🥈", "🥉")

PREMIO_ESMERALDAS = "{esmeraldas} esmeraldas"
PREMIO_ARTICULO = "el fondo exclusivo «{nombre}»"
PASE_SIGUIENTE = "Te faltan {faltan} puntos para {premio}"
PASE_COMPLETO = "¡Has completado el pase de esta temporada!"
PASE_COBRADO = "[CB]୨ ¡Pase de temporada! ୧\n[C]{nombre} llega a {puntos} puntos y se lleva {premio}."


def ficha_temporada(nombre: str, dias: int, puntos: str, meta: str, pase: list[tuple[str, str, bool]],
                    tabla: list[tuple[str, str]], motivos: list[tuple[str, int]], podio: list[str]) -> str:
    """pase: (puntos, premio, si ya llegó). tabla: (nombre, puntos). motivos: (motivo, puntos)."""
    return bloque(
        encabezado(f"Temporada de {nombre}", f"quedan {dias} días"),
        centrado(f"Tienes {puntos} puntos. {meta}"),
        "",
        "[B]Pase",
        *(f"{'✓' if hecho else '◆'} {p} puntos: {premio}" for p, premio, hecho in pase),
        "",
        "[B]Clasificación",
        *(f"{MEDALLAS[i] if i < 3 else VIÑETA} {n} — {p}" for i, (n, p) in enumerate(tabla)),
        *([] if tabla else ["Nadie tiene puntos aún. ¡Sé el primero!"]),
        "",
        "[B]Cómo se ganan puntos",
        ", ".join(f"{MOTIVOS[m]} ({p})" for m, p in motivos),
        "",
        centrado(f"Al acabar el mes, el podio gana {' / '.join(podio)} esmeraldas"),
    )


def cierre_temporada(nombre: str, podio: list[tuple[str, str, str]]) -> str:
    """podio: (nombre, puntos, esmeraldas)."""
    return bloque(
        f"[CB]୨ ¡Fin de la temporada de {nombre}! ୧",
        *(f"[C]{MEDALLAS[i]} {n} — {p} puntos · +{e} esmeraldas" for i, (n, p, e) in enumerate(podio)),
        centrado(f"Empieza una temporada nueva: todos a cero. Mira cómo va con {P}temporada"),
    )
