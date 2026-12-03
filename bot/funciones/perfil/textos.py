"""Cómo se ve tu perfil: título, fondo, marco, insignias, !armario y !vistazo."""

from bot.dibujo.estilo import VIÑETA, bloque, seccion
from bot.textos.base import P

ETIQUETA_INSIGNIAS = "Insignias"

#cada tipo de cosa: (título de su lista, cómo se pide, un ejemplo)
_TIPOS = {
    "titulo": ("Tus títulos", "titulo", "leyenda"),
    "mascota": ("Tus mascotas", "mascota", "lobo"),
    "fondo": ("Tus fondos", "fondo", "oceano"),
    "marco": ("Tus marcos", "marco", "oro"),
}
_NADA = {
    "titulo": f"No tienes títulos. Se compran en la {P}tienda.",
    "mascota": f"No tienes mascotas. Hay varias en la {P}tienda.",
    "fondo": f"Solo tienes la llanura. Hay más fondos en la {P}tienda fondos.",
    "marco": f"No tienes marcos. Mira la {P}tienda marcos.",
}

QUITADO = "Hecho, quitado de tu perfil."
QUITADOS = {
    "titulo": QUITADO,
    "mascota": QUITADO,
    "fondo": "Hecho: tu tarjeta vuelve a usar el fondo de tu perfil de AltAmino.",
    "marco": "Hecho: tu foto vuelve a su casilla de siempre.",
}
NO_LO_TIENES = f"No tienes eso. Mira lo que hay en la {P}tienda."
PUESTO = "Hecho: ahora llevas «{nombre}»."


def mis_cosas(tipo: str, cosas: list[tuple[str, bool]]) -> str:
    """!titulo, !fondo o !marco sin nada más. cosas: (nombre, si lo lleva puesto)."""
    if not cosas:
        return _NADA[tipo]
    titulo, comando, ejemplo = _TIPOS[tipo]
    return bloque(
        seccion(titulo),
        *(f"{VIÑETA} {nombre}" + (" (puesto)" if puesto else "") for nombre, puesto in cosas),
        "",
        f"Ponte otro con {P}{comando} {ejemplo}, o {P}{comando} quitar",
    )


def armario(secciones: list[tuple[str, list[tuple[str, bool]]]]) -> str:
    """Todo lo que tiene. secciones: (tipo, [(nombre, si lo lleva puesto)])."""
    partes = [seccion("Tu armario")]
    for tipo, cosas in secciones:
        titulo, comando, _ = _TIPOS[tipo]
        nombres = ", ".join(nombre + (" ✓" if puesto else "") for nombre, puesto in cosas) or "nada aún"
        partes.append(f"[B]{titulo.removeprefix('Tus ').capitalize()} ({P}{comando})")
        partes.append(nombres)
        partes.append("")
    partes.append(f"✓ es lo que llevas puesto. Tus insignias: {P}insignias")
    return bloque(*partes)


def mis_insignias(insignias: list[tuple[str, str, bool]], elegidas: bool) -> str:
    """insignias: (clave, nombre, si se ve en el perfil)."""
    if not insignias:
        return f"Aún no tienes insignias: son tus {P}logros. ¡Consigue alguno!"
    como = "Las que elegiste" if elegidas else "Se ven las 3 últimas que conseguiste"
    return bloque(
        seccion("Tus insignias"),
        *(f"{VIÑETA} {nombre} ({clave})" + (" ✓" if visible else "") for clave, nombre, visible in insignias),
        "",
        f"✓ se ven en tu perfil. {como}.",
        f"Elige hasta 3: {P}insignias cerebrito artesano constante",
        f"Para volver a las últimas: {P}insignias auto",
    )


INSIGNIAS_OK = "Hecho: en tu perfil se ven {nombres}."
INSIGNIAS_AUTO = "Hecho: en tu perfil se verán tus 3 últimas insignias."
INSIGNIAS_NO = f"Alguna de esas no es una insignia tuya. Mira las que tienes con {P}insignias."

VISTAZO_FORMATO = (f"¿Qué quieres probarte? Por ejemplo {P}vistazo fondo oceano o {P}vistazo marco oro. "
                   f"Mira lo que hay en la {P}tienda fondos y la {P}tienda marcos.")
VISTAZO_SIN_TARJETAS = "Ahora mismo las tarjetas están apagadas, así que no te lo puedo enseñar."
VISTAZO_FALLO = "Se me ha emborronado el dibujo. Prueba otra vez en un rato."
VISTAZO_TUYO = f"Así te queda «{{nombre}}». Ya es tuyo: póntelo con {P}{{tipo}} {{nombre}}"
VISTAZO_PRECIO = f"Así te quedaría «{{nombre}}». Cuesta {{precio}} esmeraldas: {P}comprar {{clave}}"
VISTAZO_EXCLUSIVO = "Así te quedaría «{nombre}». No se vende: se gana {como}."
