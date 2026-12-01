"""La granja: !granja, !plantar y !cosechar."""

from bot.dibujo.estilo import VIÑETA, bloque, seccion
from bot.textos.base import P

PARCELA_VACIA = "{numero}. Vacía"
PARCELA_LISTA = "{numero}. {cultivo}: ¡listo para cosechar!"
PARCELA_CRECIENDO = "{numero}. {cultivo}: listo en {cuando}"


def granja(nombre: str, parcelas: list[str], semillas: list[tuple[str, str, str, int]]) -> str:
    """semillas: (cultivo, precio de las semillas, lo que tarda, lo que vale cada uno al venderlo)."""
    return bloque(
        seccion(f"Granja de {nombre}"),
        *(f"{VIÑETA} {p}" for p in parcelas),
        "",
        "[B]Semillas",
        *(f"{VIÑETA} {c}: {precio} esmeraldas · {tarda} · se vende a {vale}" for c, precio, tarda, vale in semillas),
        "",
        f"Planta con {P}plantar trigo y recoge con {P}cosechar. Lo cosechado se vende con {P}vender.",
    )


PLANTAR_FORMATO = f"¿Qué quieres plantar? Por ejemplo {P}plantar trigo. Mira las semillas en {P}granja."
PLANTAR_SIN_SITIO = f"No te quedan parcelas libres. Espera a que crezca algo y usa {P}cosechar."
PLANTAR_POBRE = "Las semillas de {cultivo} cuestan {precio} esmeraldas y tienes {tienes}."
PLANTAR_OK = "Plantas {cultivo} en la parcela {numero} ({precio} esmeraldas). Estará listo en {cuando}."
COSECHAR_NADA = f"Aún no hay nada listo para cosechar. Míralo en tu {P}granja."
COSECHAR_OK = f"{{nombre}} recoge la cosecha: {{cosas}}. Véndela con {P}vender."
