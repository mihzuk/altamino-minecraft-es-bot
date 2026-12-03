"""Juegos de azar: tragaperras, rasca y gana, rueda diaria y blackjack."""

from bot.dibujo.estilo import bloque, centrado
from bot.textos.base import P

APUESTA_MALA = "La apuesta tiene que ser un número de {minimo} a {maximo} esmeraldas."
SIN_FONDOS = "No tienes {cantidad} esmeraldas. ¡Pásate por el !diario!"
RUEDA_YA = "Ya has girado la rueda hoy. Vuelve en {cuando}."
BLACKJACK_EN_MARCHA = "Ya tienes una mano de blackjack en marcha: escribe pedir o plantarse."
BLACKJACK_FORMATO = f"¿Cuánto apuestas? {P}blackjack 50"


def tragaperras(rodillos: list[str], apuesta: int, premio: int, total: int) -> str:
    if premio > apuesta:
        resultado = f"¡Premio! Ganas {premio} esmeraldas"
    elif premio:
        resultado = f"Recuperas {premio} esmeraldas"
    elif "Creeper" in rodillos and rodillos.count("Creeper") == 3:
        resultado = "¡Tres creepers! ...ssssss ¡BUM! Pierdes la apuesta"
    else:
        resultado = "Esta vez no hay suerte"
    return bloque(
        "[CB]୨ ᴛʀᴀɢᴀᴘᴇʀʀᴀꜱ ୧",
        f"[CB][ {' | '.join(rodillos)} ]",
        centrado(f"{resultado}. Ahora tienes {total}."),
    )


def rasca(premio: int, total: int) -> str:
    resultado = f"¡Te han tocado {premio} esmeraldas!" if premio else "Nada... el cartón estaba vacío."
    return bloque("[CB]୨ ʀᴀꜱᴄᴀ ʏ ɢᴀɴᴀ ୧", centrado(resultado), centrado(f"Ahora tienes {total}."))


def rueda(nombre: str, premio: int, total: int) -> str:
    return bloque(
        "[CB]୨ ʀᴜᴇᴅᴀ ᴅɪᴀʀɪᴀ ୧",
        centrado(f"{nombre} gira la rueda... ¡{premio} esmeraldas!"),
        centrado(f"Ahora tienes {total}. Mañana, otra vuelta."),
    )


def blackjack_mano(jugador: list[str], valor_jugador: int, banca: list[str], valor_banca: int | None,
                   apuesta: int) -> str:
    """Mientras se juega, de la banca solo se ve la primera carta."""
    banca_texto = " ".join(banca) if valor_banca is not None else f"{banca[0]} ?"
    return bloque(
        f"[CB]୨ ʙʟᴀᴄᴋᴊᴀᴄᴋ ୧ · {apuesta} esmeraldas",
        centrado(f"Tú: {' '.join(jugador)} ({valor_jugador})"),
        centrado(f"Bigotes: {banca_texto}" + (f" ({valor_banca})" if valor_banca is not None else "")),
        *([] if valor_banca is not None else ["[CI]Escribe pedir o plantarse"]),
    )


def blackjack_final(mano_texto: str, final: str, pago: int, total: int) -> str:
    frases = {
        "blackjack": f"¡Blackjack! Ganas {pago} esmeraldas.",
        "gana": f"¡Ganas! Te llevas {pago} esmeraldas.",
        "empate": "Empate: recuperas tu apuesta.",
        "pierde": "Gana Bigotes. Se queda con tu apuesta (y con un pescado).",
    }
    return bloque(mano_texto, "", centrado(frases[final]), centrado(f"Ahora tienes {total}."))
