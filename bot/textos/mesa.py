"""Juegos de mesa (tres en raya, conecta 4...) y el ahorcado."""

from bot.dibujo.estilo import VIÑETA, bloque, centrado, mencion, seccion
from bot.textos.base import P

#retos
RETO_FORMATO = (f"Así: {P}reto ajedrez @alguien (o damas, domino, ocholoco, duelo, 3raya, conecta4). "
                f"Con apuesta: "
                f"{P}reto ajedrez @alguien 50. "
                f"Mira los juegos con {P}juegos")
RETO_JUEGO_NO = f"No conozco ese juego. Mira cuáles hay con {P}juegos"
RETO_A_TI_MISMO = "Jugar contra ti mismo siempre acaba en empate. Reta a otra persona."
RETO_A_BIGOTES = "Me encantaría, pero si juego contra ti te ganaría siempre. Es lo que tienen los bigotes."
RETO_OCUPADO = f"Ya hay una partida o un reto en este chat. Espera a que acabe o usa {P}rendirse"
RETO_SIN_FONDOS = "No tienes {apuesta} esmeraldas para apostar."
RETO_APUESTA_MALA = "La apuesta tiene que ser un número de 1 a 10.000 esmeraldas."
SIN_RETO = "No tienes ningún reto pendiente en este chat."
RETO_RECHAZADO = "Reto rechazado. Otra vez será."
RETO_FONDOS_AL_ACEPTAR = "No se puede empezar: alguno de los dos ya no tiene {apuesta} esmeraldas."
SIN_PARTIDA = f"No hay ninguna partida en este chat. Reta a alguien con {P}reto"
NO_JUEGAS = "No estás jugando en esta partida."


def reto(retador: str, retado: str, juego: str, apuesta: int) -> str:
    con_apuesta = f" apostando {apuesta} esmeraldas" if apuesta else ""
    return bloque(
        f"[CB]⛏ ¡Reto de {juego}! ⛏",
        centrado(f"{mencion(retado)}, {retador} te reta{con_apuesta}"),
        centrado(f"Escribe {P}acepto o {P}rechazo (tienes 2 minutos)"),
    )


def turno(juego: str, tablero: str, jugador: str, como_mover: str, apuesta: int, aviso: str = "") -> str:
    return bloque(
        f"[CB]⛏ {juego} ⛏" + (f" · bote: {apuesta * 2} esmeraldas" if apuesta else ""),
        *([tablero] if tablero else []),
        *([f"[CB]{aviso}"] if aviso else []),
        centrado(f"Te toca, {mencion(jugador)}: {como_mover}"),
    )


def final(juego: str, tablero: str, ganador: str | None, premio: int, motivo: str = "") -> str:
    if ganador is None:
        resultado = "¡Empate!" + (" Cada uno recupera su apuesta." if premio else "")
    else:
        resultado = f"¡Gana {ganador}!" + (f" Se lleva {premio} esmeraldas." if premio else "")
    return bloque(
        f"[CB]⛏ {juego}: fin de la partida ⛏",
        *([tablero] if tablero else []),
        *([centrado(motivo)] if motivo else []),
        centrado(resultado),
    )


RENDICION = "{nombre} se rinde."
CADUCADA = "{nombre} ha tardado demasiado en mover."


def lista_juegos(filas: list[tuple[str, str, str]]) -> str:
    """(clave, nombre, cómo se mueve) de cada juego."""
    return bloque(
        seccion("Juegos para dos"),
        *(f"{VIÑETA} {P}reto {clave} @alguien — {nombre}: {como}" for clave, nombre, como in filas),
        "",
        f"[I]Con apuesta: {P}reto 3raya @alguien 50. Se mueve escribiendo en el chat. "
        f"{P}tablero lo enseña y {P}rendirse abandona.",
        f"[I]Para todo el chat: {P}ahorcado",
    )


#ahorcado
AHORCADO_EN_MARCHA = "Ya hay un ahorcado en marcha en este chat:"
AHORCADO_NINGUNO = f"No hay ningún ahorcado en marcha. Empieza uno con {P}ahorcado"
RESOLVER_FORMATO = f"Escribe la palabra: {P}resolver creeper"


def ahorcado(oculta: str, vidas: int, fallos: list[str], aviso: str = "") -> str:
    return bloque(
        "[CB]⛏ ᴀʜᴏʀᴄᴀᴅᴏ ⛏",
        *([centrado(aviso)] if aviso else []),
        f"[CB]{oculta}",
        centrado(f"Vidas: {'♥' * vidas}{'♡' * (6 - vidas)}" + (f" · fallos: {' '.join(fallos)}" if fallos else "")),
        f"[CI]Escribe una letra, o {P}resolver y la palabra",
    )


def ahorcado_final(palabra: str, ganado: bool, nombre: str | None) -> str:
    if ganado:
        texto = f"¡{nombre} lo ha resuelto!" if nombre else "¡Palabra completada!"
    else:
        texto = "¡Sin vidas! Un creeper se ha llevado al pobre aldeano."
    return bloque(
        "[CB]⛏ ᴀʜᴏʀᴄᴀᴅᴏ ⛏",
        f"[CB]{palabra.upper()}",
        centrado(texto),
    )
