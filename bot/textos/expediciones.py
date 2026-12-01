"""Expediciones: !expedicion y !elegir."""

from bot.dibujo.estilo import VIÑETA, bloque, centrado, seccion
from bot.textos.base import P


def lista_expediciones(zonas: list[tuple[str, str, str | None, str]]) -> str:
    """zonas: (clave, nombre, herramienta que hace falta o None, cada cuánto se puede ir)."""
    return bloque(
        seccion("Expediciones"),
        *(f"{VIÑETA} {P}expedicion {clave}: {nombre}" + (f" (hace falta {req})" if req else "")
          + f" · cada {cada}" for clave, nombre, req, cada in zonas),
        "",
        centrado("En cada encuentro eliges a o b. Si algo sale mal, vuelves con la mitad del botín."),
    )


def encuentro(numero: int, total: int, texto: str, opciones: list[tuple[str, str]]) -> str:
    return bloque(
        f"[B]Encuentro {numero} de {total}",
        texto,
        *(f"{VIÑETA} {letra}) {o}" for letra, o in opciones),
        f"[I]Elige con {P}elegir a o {P}elegir b",
    )


def paso_expedicion(lineas: list[str]) -> str:
    return bloque(*(centrado(linea) for linea in lineas))


EXPEDICION_FORMATO = f"¿A dónde? {P}expedicion mina, {P}expedicion nether o {P}expedicion end."
EXPEDICION_SALE = "[CB]⛏ {nombre} parte hacia {zona} ⛏"
EXPEDICION_EN_CURSO = f"Ya estás de expedición. Sigue con {P}elegir a o {P}elegir b (o mira dónde vas con {P}expedicion)."
EXPEDICION_REQUISITO = f"Para entrar en {{zona}} hace falta {{herramienta}}. Mira las {P}recetas."
EXPEDICION_ESPERA = "Aún estás recuperándote de tu viaje por {zona}. Podrás volver en {cuando}."
EXPEDICION_NINGUNA = f"No estás de expedición. Empieza una con {P}expedicion mina."
ELEGIR_FORMATO = f"Elige una de las opciones: {P}elegir a o {P}elegir b."
EXPEDICION_GANAS = "Al botín: {cosas}."
EXPEDICION_MOB = "¡Y un {mob} ({rareza}) se une a tu colección!"
EXPEDICION_VUELTA = "[B]Vuelves a casa con todo el botín: {cosas}."
EXPEDICION_HUIDA = "[B]Tienes que volver antes de tiempo y solo salvas la mitad del botín: {cosas}."
