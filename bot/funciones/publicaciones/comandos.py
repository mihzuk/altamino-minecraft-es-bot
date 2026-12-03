"""!publicaciones: el staff ve lo que Bigotes ha publicado en la comunidad y lo borra.

La lista sale de AltAmino cada vez (ver propias.py), así que los números son los de esa lista:
para borrar se pide confirmación con el mismo número, y se comprueba que siga siendo la misma.
"""

import logging

from bot import textos
from bot.amino import api
from bot.comandos.base import Contexto, comando
from bot.funciones.publicaciones import propias

log = logging.getLogger(__name__)

CONFIRMAR = "confirmar"


async def leer(sub_client, db, com_id, bot_id: str | None) -> list[propias.Publicacion]:
    """Las publicaciones de Bigotes en la comunidad, tal como están ahora en AltAmino."""
    if not bot_id:
        return []
    blogs = await api.blogs_de(sub_client, com_id, bot_id, propias.CANTIDAD)
    return propias.de_bigotes(blogs, bot_id, propias.tipos_guardados(db, com_id))


def enlace(com_id, blog_id: str) -> str:
    return f"[Ver blog|ndc://x{com_id}/blog/{blog_id}]"


@comando("publicaciones", solo_staff=True)
async def _publicaciones(ctx: Contexto) -> str:
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion not in ("", "borrar"):
        return textos.PUBLICACIONES_USO
    if ctx.sub_client is None:
        return textos.PUBLICACIONES_SIN_CONEXION
    try:
        publicaciones = await leer(ctx.sub_client, ctx.db, ctx.com_id, ctx.bot_id)
    except Exception as error:
        log.warning("No pude leer mis publicaciones en %s: %s", ctx.com_id, error)
        return textos.PUBLICACIONES_ERROR
    if opcion == "borrar":
        return await _borrar(ctx, publicaciones)
    if not publicaciones:
        return textos.PUBLICACIONES_NINGUNA
    return textos.lista_publicaciones([
        (p.titulo or "sin título", textos.NOMBRES_PUBLICACION[p.tipo], enlace(ctx.com_id, p.blog_id))
        for p in publicaciones
    ])


async def _borrar(ctx: Contexto, publicaciones: list[propias.Publicacion]) -> str:
    argumentos = [a.lower() for a in ctx.args[1:]]
    if not argumentos or not argumentos[0].isdigit() or argumentos[1:] not in ([], [CONFIRMAR]):
        return textos.PUBLICACIONES_USO
    numero = int(argumentos[0])
    if not 1 <= numero <= len(publicaciones):
        return textos.PUBLICACION_NO_EXISTE
    publicacion = publicaciones[numero - 1]
    if argumentos[1:] != [CONFIRMAR]:
        return textos.PUBLICACION_CONFIRMAR.format(
            titulo=publicacion.titulo, tipo=textos.NOMBRES_PUBLICACION[publicacion.tipo], numero=numero)
    try:
        await api.borrar_blog(ctx.sub_client, ctx.com_id, publicacion.blog_id)
    except Exception as error:
        log.warning("No pude borrar mi blog %s en %s: %s", publicacion.blog_id, ctx.com_id, error)
        return textos.PUBLICACION_NO_BORRADA
    propias.olvidar(ctx.db, ctx.com_id, publicacion)
    log.info("El staff borró mi publicación %s (%s) en %s", publicacion.blog_id, publicacion.tipo, ctx.com_id)
    if publicacion.tipo == propias.PRESENTACION:
        return textos.PUBLICACION_BORRADA_PRESENTACION
    if publicacion.tipo == propias.BLOG_COMANDOS:
        return textos.PUBLICACION_BORRADA_BLOG_COMANDOS
    return textos.PUBLICACION_BORRADA.format(titulo=publicacion.titulo)
