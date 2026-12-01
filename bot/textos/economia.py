"""Economía: diario, minar, inventario, vender, craftear, dar, tienda, mercado y misiones."""

from bot.dibujo.estilo import (
    SEPARADOR,
    VIÑETA,
    barra,
    bloque,
    centrado,
    cierre,
    lista,
    seccion,
)
from bot.textos.base import P

#economía
DIARIO_YA = "Ya has cobrado hoy. Vuelve mañana, que los aldeanos no regalan esmeraldas dos veces."


def diario(esmeraldas: int, racha: int, total: int) -> str:
    if racha > 1:
        #la barra se llena con una semana de racha
        racha_texto = f"Racha: {racha} días {barra(min(racha, 7), 7)}"
    else:
        racha_texto = "Vuelve mañana para empezar una racha"
    return bloque(
        "[CB]⛏ ʀᴇᴄᴏᴍᴘᴇɴꜱᴀ ᴅɪᴀʀɪᴀ ⛏",
        SEPARADOR,
        f"[CB]{VIÑETA} +{esmeraldas} esmeraldas",
        f"[C]{VIÑETA} {racha_texto}",
        centrado(f"Ahora tienes {total}"),
        SEPARADOR,
        cierre("Vuelve mañana, aventurero"),
    )


ESPERA_ACCION = f"Aún estás descansando. Podrás {P}{{accion}} otra vez en {{cuando}}."


def accion_economia(frase: str, espera: str, herramienta: str | None = None) -> str:
    con = f" · con {herramienta}" if herramienta else ""
    return bloque(
        centrado(f"⛏ {frase} ⛏"),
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
MISION_COMPLETA = "[CB]⛏ ¡Misión cumplida! {mision}: +{premio} esmeraldas ⛏"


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
CRAFTEAR_ESCUDO = "¡Has crafteado un escudo! Cuando un jefe contraataque, a veces lo pararás."

DAR_FORMATO = f"Escribe a quién y cuánto: {P}dar @alguien 50 o {P}dar @alguien 3 diamante"
DAR_A_TI_MISMO = "Darte cosas a ti mismo no cambia nada. Bigotes lo ha comprobado."
DAR_A_BIGOTES = "Gracias, pero los gatos no usan esmeraldas. Con un pescado me apaño."
DAR_NO_TIENES = "No tienes tantas: {cosa}."
DAR_OK = "{de} le da {cosa} a {para}. ¡Qué generosidad!"
DAR_LIMITE = ("Cada día se puede regalar como mucho el valor de {maximo} esmeraldas (los materiales "
              "cuentan por lo que valen). Hoy aún puedes dar {queda}.")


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
        f"Para tu tarjeta de perfil: {P}tienda fondos y {P}tienda marcos",
        f"Tienes {tienes} esmeraldas. Compra con {P}comprar y lo de entre paréntesis",
    )


_SECCIONES_TARJETA = {
    "fondo": ("Fondos para tu perfil", "fondo nether"),
    "marco": ("Marcos para tu foto", "marco oro"),
}


def tienda_tarjeta(tipo: str, articulos, tienes: str) -> str:
    """!tienda fondos o !tienda marcos. Cada fila: (clave, nombre, precio, si ya lo tiene)."""
    titulo, ejemplo = _SECCIONES_TARJETA[tipo]
    return bloque(
        seccion(titulo),
        lista([(nombre, "ya lo tienes" if comprado else f"{precio} esmeraldas")
               for _, nombre, precio, comprado in articulos]),
        "",
        f"Mira cómo te queda antes de comprar: {P}vistazo {ejemplo}",
        f"Tienes {tienes} esmeraldas. Compra con {P}comprar {ejemplo}",
    )


COMPRAR_FORMATO = f"¿Qué quieres comprar? Mira la {P}tienda y escribe {P}comprar lobo"
COMPRAR_YA = "Ya tienes {nombre}."
COMPRAR_EXCLUSIVO = "«{nombre}» no se vende: se gana {como}."
COMPRAR_POBRE = "{nombre} cuesta {precio} esmeraldas y tienes {tienes}. ¡A minar!"
COMPRAR_TITULO = "¡Comprado! Desde ahora en tu perfil pone «{nombre}»."
COMPRAR_MASCOTA = f"¡Comprado! Tu nueva mascota: {{nombre}}. Llámala con {P}mascota."
COMPRAR_FONDO = f"¡Comprado! Tu tarjeta ya luce el fondo «{{nombre}}». Mírala con {P}perfil."
COMPRAR_MARCO = f"¡Comprado! Tu foto ya lleva el «{{nombre}}». Mírala con {P}perfil."
#lo que se dice al comprar cada tipo de cosa
COMPRADO = {"titulo": COMPRAR_TITULO, "mascota": COMPRAR_MASCOTA, "fondo": COMPRAR_FONDO, "marco": COMPRAR_MARCO}
SIN_MASCOTA = f"No tienes mascota. Hay varias en la {P}tienda."


MERCADO_FORMATO = (f"Así: {P}mercado vender diamante 3 100 (3 diamantes por 100 esmeraldas), "
                   f"{P}mercado comprar 2 o {P}mercado quitar 2")
MERCADO_CARO = "Como mucho {maximo} esmeraldas por oferta."
MERCADO_LIMITE = f"Ya tienes {{maximo}} ofertas. Quita alguna con {P}mercado quitar y su número."
MERCADO_PUESTA = "Oferta #{numero} puesta: {cosa} por {precio} esmeraldas. Te aviso si alguien la compra."
MERCADO_NO_EXISTE = f"Esa oferta ya no está. Mira las que hay con {P}mercado"
MERCADO_NO_ES_TUYA = "Esa oferta no es tuya."
MERCADO_QUITADA = "Oferta retirada. Recuperas {cosa}."
MERCADO_PROPIA = "No puedes comprar tu propia oferta. Para retirarla: !mercado quitar y su número."
MERCADO_VENDIDA = ("{comprador} compra {cosa} a {vendedor} por {precio} esmeraldas. ¡Trato hecho! "
                   "{vendedor} recibe {recibe} (Bigotes se queda {comision} de comisión).")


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
