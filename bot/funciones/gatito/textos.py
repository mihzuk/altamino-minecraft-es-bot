"""Bigotes como mascota de la comunidad: !gatito, !alimentar, !jugar y !cepillar."""

from bot.dibujo.estilo import GATO, VIÑETA, bloque, centrado
from bot.textos.base import P

#lo que dice según cómo está
HUMOR_GATITO = {
    "feliz": [
        "Bigotes ronronea tan fuerte que espanta a los creepers.",
        "Bigotes da vueltas por el chat con la cola bien alta.",
        "Bigotes se tumba panza arriba. Hoy es un gran día.",
    ],
    "normal": [
        "Bigotes vigila el chat desde lo alto de una torre.",
        "Bigotes se lame una pata, tranquilo.",
        "Bigotes bosteza. Un poco de atención no le vendría mal.",
    ],
    "triste": [
        "Bigotes mira la lluvia por la ventana... Se siente solo.",
        "Bigotes tiene las orejas gachas. ¿Nadie quiere jugar?",
        "Bigotes se ha escondido debajo de un cofre.",
    ],
    "hambriento": [
        "Bigotes maúlla mirando el río. ¡Tiene hambre!",
        "A Bigotes le suenan las tripas más que un ghast.",
        "Bigotes ha intentado pescar con la pata. Sin suerte.",
    ],
}
NOMBRES_CUIDADO = {"comida": "Comida", "animo": "Ánimo", "pelo": "Pelo"}


def estado_gatito(frase: str, barras: list[tuple[str, str]], bono: int, mejores: list[tuple[str, int]]) -> str:
    return bloque(
        f"[CB]{GATO} ʙɪɢᴏᴛᴇꜱ {GATO}",
        centrado(frase),
        *(f"{VIÑETA} {nombre}: {barra}" for nombre, barra in barras),
        *([centrado(f"¡Está feliz! El {P}diario de todos da un {bono} % más.")] if bono else []),
        *([centrado("Quien más le cuida: " + ", ".join(f"{n} ({v})" for n, v in mejores))] if mejores else []),
        centrado(f"Cuídale con {P}alimentar (un pescado), {P}jugar y {P}cepillar"),
    )


GATITO_CUIDADOS = {
    "alimentar": [
        "{nombre} le da un {pescado} a Bigotes, que se lo come en dos bocados.",
        "{nombre} le prepara un {pescado}. Bigotes ronronea con la boca llena.",
    ],
    "jugar": [
        "{nombre} le lanza un ovillo de lana a Bigotes. ¡Lo caza al vuelo!",
        "{nombre} juega con Bigotes al escondite entre los cofres.",
        "{nombre} mueve una pluma y Bigotes salta como un conejo.",
    ],
    "cepillar": [
        "{nombre} cepilla a Bigotes. Su pelo brilla como el oro.",
        "{nombre} le quita los nudos a Bigotes. Queda suave como la lana.",
    ],
}


def cuidado_gatito(frase: str, cosa: str, barra: str, premio: int, animado: bool, bono: int) -> str:
    return bloque(
        centrado(frase),
        centrado(f"{cosa}: {barra}"),
        centrado(f"Bigotes te da las gracias con {premio} esmeraldas."),
        *([f"[CB]¡Bigotes está feliz! El {P}diario de todos da un {bono} % más."] if animado else []),
    )


GATITO_ESPERA = {
    "alimentar": "Bigotes aún está lleno. Podrás darle de comer otra vez en {cuando}.",
    "jugar": "Bigotes está descansando de tanto jugar. Vuelve en {cuando}.",
    "cepillar": "Bigotes ya está bien peinado. Vuelve a cepillarle en {cuando}.",
}
GATITO_SIN_PESCADO = f"Bigotes solo come pescado y no llevas ninguno. ¡Prueba con {P}pescar!"
DIARIO_BONO = "[C]Bigotes está feliz: +{bono} esmeraldas de regalo"
