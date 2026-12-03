"""Las publicaciones de Bigotes en cada comunidad: cuáles tiene de verdad, de qué tipo es cada una
y si una nueva repetiría alguna, para no llenar el feed de lo mismo.

Quien sabe qué blogs tiene Bigotes es AltAmino (el staff también puede borrarlos desde la app),
así que la lista se le pide cada vez y aquí solo se interpreta. De sus publicaciones fijas,
Bigotes recuerda el ID con la clave de siempre: la presentación (comunidad/presentaciones) y el
blog de comandos (cuenta/blog). Este módulo las reconoce y, al borrarlas, las olvida.
"""

import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass

from bot.funciones.comunidad import presentaciones
from bot.funciones.cuenta import blog
from bot.funciones.publicaciones.tipos import BLOG_COMANDOS, OTRA, PRESENTACION

__all__ = ["BLOG_COMANDOS", "OTRA", "PRESENTACION", "Publicacion"]

#cuántas publicaciones de Bigotes se piden a AltAmino (las más nuevas)
CANTIDAD = 25


@dataclass(frozen=True)
class Publicacion:
    blog_id: str
    titulo: str
    #la huella de su texto, para reconocer uno igual aunque cambien los adornos
    huella: str
    tipo: str = OTRA


#lo que no es texto: códigos de formato e imágenes de Amino; los enlaces se quedan en su palabra
_CODIGO = re.compile(r"\[(?:[CBIUS]+|IMG=[^\]]*)\]", re.IGNORECASE)
_ENLACE = re.compile(r"\[([^\]|]+)\|[^\]]+\]")
_PALABRA = re.compile(r"\w+")


def normalizar(texto: str | None) -> str:
    """Solo las palabras, en minúscula: así dos textos iguales con otro formato coinciden."""
    texto = _CODIGO.sub(" ", _ENLACE.sub(r"\1", texto or ""))
    return " ".join(_PALABRA.findall(texto.casefold()))


def huella(texto: str | None) -> str:
    return hashlib.sha256(normalizar(texto).encode("utf-8")).hexdigest()[:16]


#cada publicación fija de Bigotes: cómo se lee su ID guardado y cómo se olvida
_FIJAS: dict[str, tuple[Callable[..., str | None], Callable[..., None]]] = {
    PRESENTACION: (presentaciones.publicada, presentaciones.olvidar_publicada),
    BLOG_COMANDOS: (lambda db, com_id: blog.guardado(db, com_id)[0],
                    lambda db, com_id: blog.apuntar(db, com_id, None)),
}


def tipos_guardados(db, com_id) -> dict[str, str]:
    """El tipo de cada publicación fija que Bigotes recuerda en esa comunidad, por su ID."""
    tipos = {}
    for tipo, (leer, _) in _FIJAS.items():
        blog_id = leer(db, com_id)
        if blog_id:
            tipos[blog_id] = tipo
    return tipos


def de_bigotes(blogs: list[dict], bot_id: str | None, tipos: dict[str, str]) -> list[Publicacion]:
    """Las publicaciones de la lista que son de Bigotes, con su tipo si es una de las fijas."""
    publicaciones = []
    for datos in blogs:
        blog_id = datos.get("blogId")
        autor = (datos.get("author") or {}).get("uid")
        if not blog_id or (bot_id and autor and autor != bot_id):
            continue
        publicaciones.append(Publicacion(
            blog_id=blog_id,
            titulo=(datos.get("title") or "").strip(),
            huella=huella(datos.get("content")),
            tipo=tipos.get(blog_id, OTRA),
        ))
    return publicaciones


def repetida(publicaciones: list[Publicacion], titulo: str, contenido: str) -> Publicacion | None:
    """La publicación de Bigotes que ya dice lo mismo (mismo título o mismo texto), si la hay."""
    mismo_titulo = normalizar(titulo)
    misma_huella = huella(contenido)
    for publicacion in publicaciones:
        if publicacion.huella == misma_huella or (mismo_titulo and normalizar(publicacion.titulo) == mismo_titulo):
            return publicacion
    return None


def olvidar(db, com_id, publicacion: Publicacion) -> None:
    """Tras borrarla, Bigotes deja de recordarla: así puede volver a prepararla si el staff quiere."""
    fija = _FIJAS.get(publicacion.tipo)
    if fija is not None:
        fija[1](db, com_id)
