"""Economía: diario, minar, inventario, vender, craftear, dar, tienda, mercado y misiones."""

from bot.dibujo.estilo import (
    VIÑETA,
    bloque,
    centrado,
    lista,
    seccion,
)
from bot.textos.base import P

#economía
DIARIO_YA = "Ya has cobrado hoy. Vuelve mañana, que los aldeanos no regalan esmeraldas dos veces."


def diario(esmeraldas: int, racha: int, total: int) -> str:
    racha_texto = f"Racha de {racha} días seguidos" if racha > 1 else "Vuelve mañana para empezar una racha"
    return bloque(
        "[CB]✦ ʀᴇᴄᴏᴍᴘᴇɴꜱᴀ ᴅɪᴀʀɪᴀ ✦",
        centrado(f"+{esmeraldas} esmeraldas"),
        centrado(racha_texto),
        centrado(f"Ahora tienes {total}"),
    )


ESPERA_ACCION = f"Aún estás descansando. Podrás {P}{{accion}} otra vez en {{cuando}}."


def accion_economia(frase: str, espera: str, herramienta: str | None = None) -> str:
    con = f" · con {herramienta}" if herramienta else ""
    return bloque(
        centrado(f"✦ {frase} ✦"),
        f"[CI]Véndelo con {P}vender · otra vez en {espera}{con}",
    )


def inventario(nombre: str, esmeraldas: str, filas: list[tuple[str, str]],
               herramientas: list[str] | None = None) -> str:
    return bloque(
        seccion(f"Inventario de {nombre}"),
        f"[B]Esmeraldas: {esmeraldas}",
        *([f"[I]Herramientas: {', '.join(herramientas)}"] if herramientas else []),
        lista(filas) if filas else f"Vacío. Prueba con {P}minar, {P}pescar o {P}talar.",
    )


ESMERALDAS_TUYAS = "Tienes {cantidad} esmeraldas."
ESMERALDAS_DE = "{nombre} tiene {cantidad} esmeraldas."
VENDER_FORMATO = f"¿Qué vendes? {P}vender diamante 2, {P}vender carbón o {P}vender todo"
VENDER_NADA = f"No tienes nada que vender. Prueba con {P}minar, {P}pescar o {P}talar."
VENDER_NO_TIENES = "No tienes tantos. De {material} tienes {tienes}."
VENDER_OK = "Vendido: {cosas}. Ganas {ganado} esmeraldas y ahora tienes {total}."


VENDER_SIN_PRECIO = "{material} no se puede vender: sirve para craftear."
MISION_COMPLETA = "[CB]✦ ¡Misión cumplida! {mision}: +{premio} esmeraldas ✦"


def recetas(filas: list[tuple[str, str]]) -> str:
    return bloque(
        seccion("Mesa de crafteo"),
        lista(filas),
        "",
        f"Craftea con {P}craftear y el nombre",
    )


CRAFTEAR_FORMATO = f"¿Qué quieres craftear? Por ejemplo: {P}craftear palos. Mira {P}recetas."
CRAFTEAR_FALTA = "Te falta material para {cosa}. Necesitas: {necesitas}."
CRAFTEAR_YA_LA_TIENES = "Ya tienes {herramienta}. Las herramientas de Bigotes no se rompen."
CRAFTEAR_OK = "Crafteado: {cosa} (gastas {gasto})."
CRAFTEAR_HERRAMIENTA = f"¡Has crafteado {{herramienta}}! Desde ahora te irá mejor al usar {P}{{accion}}."

DAR_FORMATO = f"Escribe a quién y cuánto: {P}dar @alguien 50 o {P}dar @alguien 3 diamante"
DAR_A_TI_MISMO = "Darte cosas a ti mismo no cambia nada. Bigotes lo ha comprobado."
DAR_A_BIGOTES = "Gracias, pero los gatos no usan esmeraldas. Con un pescado me apaño."
DAR_NO_TIENES = "No tienes tantas: {cosa}."
DAR_OK = "{de} le da {cosa} a {para}. ¡Qué generosidad!"


def tienda(titulos, mascotas, tienes: str) -> str:
    """Cada fila: (clave, nombre, precio, si ya lo tiene)."""

    def filas(articulos):
        return lista([(f"{nombre} ({clave})", "ya lo tienes" if comprado else f"{precio} esmeraldas")
                      for clave, nombre, precio, comprado in articulos])

    return bloque(
        seccion("Tienda de Bigotes"),
        "[B]Títulos (salen en tu perfil)",
        filas(titulos),
        "",
        "[B]Mascotas",
        filas(mascotas),
        "",
        f"Tienes {tienes} esmeraldas. Compra con {P}comprar y lo de entre paréntesis",
    )


COMPRAR_FORMATO = f"¿Qué quieres comprar? Mira la {P}tienda y escribe {P}comprar lobo"
COMPRAR_YA = "Ya tienes {nombre}."
COMPRAR_EXCLUSIVO = f"«{{nombre}}» no se vende: se gana en el reto semanal de construcción ({P}desafio)."
COMPRAR_POBRE = "{nombre} cuesta {precio} esmeraldas y tienes {tienes}. ¡A minar!"
COMPRAR_TITULO = "¡Comprado! Desde ahora en tu perfil pone «{nombre}»."
COMPRAR_MASCOTA = f"¡Comprado! Tu nueva mascota: {{nombre}}. Llámala con {P}mascota."
QUITADO = "Hecho, quitado de tu perfil."
NO_LO_TIENES = f"No tienes eso. Mira lo que hay en la {P}tienda."
PUESTO = "Hecho: ahora llevas «{nombre}»."
SIN_MASCOTA = f"No tienes mascota. Hay varias en la {P}tienda."


def mis_titulos(titulos: list[str]) -> str:
    if not titulos:
        return f"No tienes títulos. Se compran en la {P}tienda."
    return bloque(
        seccion("Tus títulos"),
        *(f"{VIÑETA} {t}" for t in titulos),
        "",
        f"Ponte uno con {P}titulo y su nombre, o {P}titulo quitar",
    )


MERCADO_FORMATO = (f"Así: {P}mercado vender diamante 3 100 (3 diamantes por 100 esmeraldas), "
                   f"{P}mercado comprar 2 o {P}mercado quitar 2")
MERCADO_CARO = "Como mucho {maximo} esmeraldas por oferta."
MERCADO_LIMITE = f"Ya tienes {{maximo}} ofertas. Quita alguna con {P}mercado quitar y su número."
MERCADO_PUESTA = "Oferta #{numero} puesta: {cosa} por {precio} esmeraldas. Te aviso si alguien la compra."
MERCADO_NO_EXISTE = f"Esa oferta ya no está. Mira las que hay con {P}mercado"
MERCADO_NO_ES_TUYA = "Esa oferta no es tuya."
MERCADO_QUITADA = "Oferta retirada. Recuperas {cosa}."
MERCADO_PROPIA = "No puedes comprar tu propia oferta. Para retirarla: !mercado quitar y su número."
MERCADO_VENDIDA = "{comprador} compra {cosa} a {vendedor} por {precio} esmeraldas. ¡Trato hecho!"


def mercado(filas: list[tuple[str, str]]) -> str:
    return bloque(
        seccion("Mercado"),
        lista(filas) if filas else "No hay nada a la venta ahora mismo.",
        "",
        f"Compra con {P}mercado comprar y el número. Vende con {P}mercado vender",
    )


def misiones(filas: list[tuple[str, str]]) -> str:
    return bloque(
        seccion("Misiones de hoy"),
        lista(filas),
        "",
        "Se cumplen solas al hacerlas. Mañana, otras",
    )
