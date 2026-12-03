"""Tu perfil y cómo se ve: !perfil, lo que te pones en la tarjeta (!titulo, !fondo, !marco,
!insignias), lo que tienes (!armario) y cómo te quedaría algo antes de comprarlo (!vistazo).

Qué lleva puesto cada uno lo guarda bot/funciones/perfil/apariencia.py; aquí solo se junta y se dibuja.
"""

import asyncio

from bot import textos
from bot.amino import fotos
from bot.comandos.base import Contexto, Respuesta, comando, fecha, miles, objetivo_perfil
from bot.dibujo import iconos
from bot.dibujo.tarjetas import DatosPerfil, tarjeta_perfil
from bot.funciones.clanes import clanes
from bot.funciones.coleccion import coleccion
from bot.funciones.comunidad import logros
from bot.funciones.economia import reglas_economia
from bot.funciones.economia.reglas_economia import TIENDA
from bot.funciones.perfil import apariencia
from bot.funciones.perfil.apariencia import Apariencia


@comando("perfil", perfil_nativo=True, persona=True)
async def _perfil(ctx: Contexto):
    user_id = objetivo_perfil(ctx.menciones, ctx.autor_id)
    #easter egg: si le piden su propio perfil
    if ctx.bot_id and user_id == ctx.bot_id:
        return textos.PERFIL_YO
    usuario = ctx.db.usuario(ctx.com_id, user_id)
    nativo = ctx.perfil_nativo
    if usuario is None and nativo is None:
        return textos.PERFIL_DESCONOCIDO
    puesto = apariencia.de(ctx.db, ctx.com_id, user_id)
    texto = _perfil_texto(ctx, user_id, usuario, nativo, puesto)
    #!perfil texto: la versión escrita aunque las tarjetas estén activadas
    if not ctx.tarjetas or "texto" in (a.lower() for a in ctx.args):
        return texto
    imagen = await _tarjeta(ctx, user_id, usuario, nativo, puesto)
    if imagen is None:
        return texto
    return Respuesta(textos.PIE_PERFIL.format(nombre=_nombre(usuario, nativo)), imagen=imagen, respaldo=texto)


def _nombre(usuario, nativo) -> str:
    return textos.nombre((usuario and usuario.nickname) or getattr(nativo, "nickname", None))


async def _tarjeta(ctx: Contexto, user_id: str, usuario, nativo, puesto: Apariencia) -> bytes | None:
    """La tarjeta de perfil como imagen. None si no se pudo dibujar."""
    try:
        foto, logo, fondo = await fotos.descargar_varias(
            [getattr(nativo, "icon", None), ctx.foto_bot, fondo_de_perfil(nativo)])
        datos = _datos_tarjeta(ctx, user_id, usuario, nativo, puesto)
        datos.foto, datos.fondo = foto, fondo
        return await asyncio.to_thread(tarjeta_perfil, datos, logo)
    except Exception:
        return None


def _datos_tarjeta(ctx: Contexto, user_id: str, usuario, nativo, puesto: Apariencia) -> DatosPerfil:
    """Todo lo que va en la tarjeta menos las fotos, que se descargan aparte."""
    datos = []
    reputacion = getattr(nativo, "reputation", None)
    if reputacion is not None:
        datos.append(("reputación", miles(round(float(reputacion)))))
    if usuario is not None:
        datos.append(("mensajes", miles(usuario.mensajes)))
        datos.append(("trivia", miles(usuario.aciertos_trivia)))
        if usuario.gracias:
            datos.append(("gracias", miles(usuario.gracias)))
    subtitulo = (textos.TARJETA_DESDE.format(desde=fecha(usuario.primera_vez)) if usuario
                 else textos.TARJETA_SIN_MENSAJES)
    pareja = ctx.db.pareja(ctx.com_id, user_id)
    if pareja is not None:
        subtitulo = textos.TARJETA_CASADO.format(pareja=textos.nombre(pareja.pareja_nick))
    #delante, su clan y el título comprado en la tienda
    clan = clanes.de(ctx.db, ctx.com_id, user_id)
    if clan is not None:
        subtitulo = f"Clan {clan.nombre} · {subtitulo}"
    if puesto.titulo:
        subtitulo = f"«{ctx.tema.adaptar(TIENDA[puesto.titulo].nombre)}» · {subtitulo}"
    insignias = apariencia.insignias_visibles(ctx.db, ctx.com_id, user_id, puesto)
    favorito = _favorito(ctx, user_id, puesto)
    return DatosPerfil(
        _nombre(usuario, nativo), nivel=getattr(nativo, "level", None), datos=datos, subtitulo=subtitulo,
        escena=puesto.fondo.removeprefix("fondo_") if puesto.fondo else None,
        marco=puesto.marco.removeprefix("marco_") if puesto.marco else None,
        insignias=[iconos.POR_NOMBRE.get(logro.icono, iconos.ESTRELLA) for logro in insignias],
        favorito=favorito.icono if favorito else None,
        tema=ctx.tema.clave,
    )


def _favorito(ctx: Contexto, user_id: str, puesto: Apariencia) -> coleccion.Mob | None:
    """Su mob favorito, si aún lo tiene (puede haberlo cambiado o liberado)."""
    if puesto.favorito is None or puesto.favorito not in coleccion.de(ctx.db, ctx.com_id, user_id, ctx.tema.carpeta):
        return None
    return coleccion.catalogo()[puesto.favorito]


def _primera_imagen(lista) -> str | None:
    """De una lista de medios de AltAmino ([[100, enlace, ...], ...]), el enlace de la primera
    imagen (el tipo 100 es imagen)."""
    for medio in lista or []:
        if isinstance(medio, (list, tuple)) and len(medio) > 1 and medio[0] == 100 and medio[1]:
            return medio[1]
    return None


def fondo_de_perfil(nativo) -> str | None:
    """El enlace del fondo del perfil; si no tiene, la primera foto de su galería (la portada)."""
    if nativo is None:
        return None
    extensiones = getattr(nativo, "extensions", None) or {}
    estilo = extensiones.get("style") or {}
    return (_primera_imagen(estilo.get("backgroundMediaList"))
            or _primera_imagen(getattr(nativo, "media_list", None)))


def _perfil_texto(ctx: Contexto, user_id: str, usuario, nativo, puesto: Apariencia) -> str:
    """La ficha escrita, como antes de las tarjetas."""
    filas = []
    if puesto.titulo:
        filas.append((textos.ETIQUETA_TITULO, TIENDA[puesto.titulo].nombre))
    #nivel y reputación de AltAmino, si se pudieron consultar
    if nativo is not None and getattr(nativo, "level", None) is not None:
        filas.append((textos.ETIQUETA_NIVEL, str(nativo.level)))
    if nativo is not None and getattr(nativo, "reputation", None) is not None:
        filas.append((textos.ETIQUETA_REPUTACION, miles(round(float(nativo.reputation)))))
    #lo que ha visto Bigotes
    if usuario is not None:
        filas.append((textos.ETIQUETA_MENSAJES, str(usuario.mensajes)))
        filas.append((textos.ETIQUETA_DESDE, "el " + fecha(usuario.primera_vez)))
        if usuario.aciertos_trivia:
            filas.append((textos.ETIQUETA_TRIVIA, str(usuario.aciertos_trivia)))
        if usuario.gracias:
            filas.append((textos.ETIQUETA_GRACIAS, str(usuario.gracias)))
        if usuario.esmeraldas:
            filas.append((textos.ETIQUETA_ESMERALDAS, miles(usuario.esmeraldas)))
    if puesto.mascota:
        filas.append((textos.ETIQUETA_MASCOTA, TIENDA[puesto.mascota].nombre))
    favorito = _favorito(ctx, user_id, puesto)
    if favorito:
        filas.append((textos.ETIQUETA_FAVORITO, favorito.nombre))
    clan = clanes.de(ctx.db, ctx.com_id, user_id)
    if clan is not None:
        filas.append((textos.ETIQUETA_CLAN, f"{clan.nombre} (nivel {clan.nivel})"))
    pareja = ctx.db.pareja(ctx.com_id, user_id)
    if pareja is not None:
        filas.append((textos.ETIQUETA_PAREJA, textos.nombre(pareja.pareja_nick)
                      + " desde el " + fecha(pareja.desde)))
    insignias = apariencia.insignias_visibles(ctx.db, ctx.com_id, user_id, puesto)
    if insignias:
        filas.append((textos.ETIQUETA_INSIGNIAS, " · ".join(logro.nombre for logro in insignias)))
    return textos.perfil(_nombre(usuario, nativo), filas)


# ---------- ponerse cosas ----------

def cambiar_puesto(ctx: Contexto, tipo: str) -> str | None:
    """!titulo leyenda, !fondo oceano, !marco oro...: se pone otra de las que ya tiene, o se la
    quita con "quitar". None si no se pidió nada (entonces cada comando enseña lo suyo)."""
    if not ctx.args:
        return None
    if ctx.args[0].lower() == "quitar":
        apariencia.poner(ctx.db, ctx.com_id, ctx.autor_id, tipo, None)
        return textos.QUITADOS[tipo]
    clave = apariencia.buscar_suyo(ctx.db, ctx.com_id, ctx.autor_id, tipo, " ".join(ctx.args), ctx.tema)
    if clave is None:
        return textos.NO_LO_TIENES
    apariencia.poner(ctx.db, ctx.com_id, ctx.autor_id, tipo, clave)
    return textos.PUESTO.format(nombre=TIENDA[clave].nombre)


def _registrar_ranura(tipo: str) -> None:
    """!titulo, !fondo y !marco: sin nada, la lista de los que tienes; con un nombre, te lo pones."""

    def accion(ctx: Contexto) -> str:
        cambio = cambiar_puesto(ctx, tipo)
        if cambio is not None:
            return cambio
        puesto = getattr(apariencia.de(ctx.db, ctx.com_id, ctx.autor_id), tipo)
        suyos = apariencia.suyos(ctx.db, ctx.com_id, ctx.autor_id, tipo)
        return textos.mis_cosas(tipo, [(TIENDA[c].nombre, c == puesto) for c in suyos])

    comando(tipo)(accion)


for _tipo in ("titulo", "fondo", "marco"):
    _registrar_ranura(_tipo)


@comando("insignias")
def _insignias(ctx: Contexto) -> str:
    if not ctx.args:
        puesto = apariencia.de(ctx.db, ctx.com_id, ctx.autor_id)
        visibles = apariencia.insignias_visibles(ctx.db, ctx.com_id, ctx.autor_id, puesto)
        tiene = logros.conseguidos(ctx.db, ctx.com_id, ctx.autor_id)
        suyas = [logro for logro in logros.catalogo() if logro.clave in tiene]
        return textos.mis_insignias([(lg.clave, lg.nombre, lg in visibles) for lg in suyas],
                                    elegidas=bool(puesto.insignias))
    texto = " ".join(ctx.args)
    if texto.lower() in ("auto", "quitar"):
        apariencia.elegir_insignias(ctx.db, ctx.com_id, ctx.autor_id, [])
        return textos.INSIGNIAS_AUTO
    #varias con espacios en el nombre se separan con comas; si no, cada palabra es una clave
    partes = [p for p in (texto.split(",") if "," in texto else ctx.args) if p.strip()]
    elegidas = apariencia.elegir_insignias(ctx.db, ctx.com_id, ctx.autor_id, partes, ctx.tema)
    if elegidas is None:
        return textos.INSIGNIAS_NO
    return textos.INSIGNIAS_OK.format(nombres=" · ".join(lg.nombre for lg in elegidas))


@comando("armario")
def _armario(ctx: Contexto) -> str:
    puesto = apariencia.de(ctx.db, ctx.com_id, ctx.autor_id)
    secciones = []
    for tipo in apariencia.TIPOS_TIENDA:
        llevado = getattr(puesto, tipo)
        suyos = apariencia.suyos(ctx.db, ctx.com_id, ctx.autor_id, tipo)
        secciones.append((tipo, [(TIENDA[c].nombre, c == llevado) for c in suyos]))
    return textos.armario(secciones)


@comando("vistazo", perfil_nativo=True)
async def _vistazo(ctx: Contexto):
    """!vistazo fondo oceano: tu tarjeta con eso puesto, antes de comprarlo."""
    clave = reglas_economia.buscar(TIENDA, " ".join(ctx.args), tema=ctx.tema) if ctx.args else None
    if clave is None or TIENDA[clave].tipo not in ("titulo", "fondo", "marco") or not TIENDA[clave].hay_en(ctx.tema):
        return textos.VISTAZO_FORMATO
    if not ctx.tarjetas:
        return textos.VISTAZO_SIN_TARJETAS
    usuario = ctx.db.usuario(ctx.com_id, ctx.autor_id)
    articulo = TIENDA[clave]
    puesto = apariencia.de(ctx.db, ctx.com_id, ctx.autor_id).con(clave)
    imagen = await _tarjeta(ctx, ctx.autor_id, usuario, ctx.perfil_nativo, puesto)
    if imagen is None:
        return textos.VISTAZO_FALLO
    if apariencia.tiene(ctx.db, ctx.com_id, ctx.autor_id, clave):
        pie = textos.VISTAZO_TUYO.format(nombre=articulo.nombre, tipo=articulo.tipo)
    elif articulo.exclusivo:
        pie = textos.VISTAZO_EXCLUSIVO.format(nombre=articulo.nombre, como=articulo.se_gana)
    else:
        pie = textos.VISTAZO_PRECIO.format(nombre=articulo.nombre, precio=miles(articulo.precio), clave=clave)
    return Respuesta(pie, imagen=imagen, respaldo=pie)
