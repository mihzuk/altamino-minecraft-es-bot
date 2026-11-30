"""Perfil, rankings, agradecimientos, cumpleaños, reglas y llevar a Bigotes a otros chats."""

import asyncio

from bot import textos
from bot.amino import api, fotos
from bot.comandos.base import (
    COMANDOS,
    Contexto,
    Respuesta,
    comando,
    fecha,
    miles,
    nick_de,
    objetivo_perfil,
    redondeado,
)
from bot.dibujo.tarjetas import DatosPerfil, FilaTop, tarjeta_perfil, tarjeta_top
from bot.nucleo import tiempo
from bot.sistemas import cumpleanos, equipo, normas, ranking, reglas_economia


@comando("reglas")
def _reglas(ctx: Contexto) -> str:
    enlace = ctx.ajustes.valor("normas") if ctx.ajustes else ""
    return textos.reglas(normas.lista(ctx.db), enlace)


@comando("staff")
async def _staff(ctx: Contexto) -> str:
    if ctx.sub_client is None:
        return textos.STAFF_DESCONOCIDO
    actual = await equipo.actual(ctx.sub_client, ctx.com_id)
    return textos.staff_actual(actual.lideres, actual.curadores)


@comando("perfil", perfil_nativo=True)
async def _perfil(ctx: Contexto):
    user_id = objetivo_perfil(ctx.menciones, ctx.autor_id)
    #easter egg: si le piden su propio perfil
    if ctx.bot_id and user_id == ctx.bot_id:
        return textos.PERFIL_YO
    usuario = ctx.db.usuario(ctx.com_id, user_id)
    nativo = ctx.perfil_nativo
    if usuario is None and nativo is None:
        return textos.PERFIL_DESCONOCIDO
    texto = _perfil_texto(usuario, nativo, ctx.db.pareja(ctx.com_id, user_id))
    #!perfil texto: la versión escrita aunque las tarjetas estén activadas
    if not ctx.tarjetas or "texto" in (a.lower() for a in ctx.args):
        return texto

    nombre = textos.nombre((usuario and usuario.nickname) or getattr(nativo, "nickname", None))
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
    #el título comprado en la tienda va delante
    titulo = reglas_economia.TIENDA.get(usuario.titulo) if usuario and usuario.titulo else None
    if titulo is not None:
        subtitulo = f"«{titulo.nombre}» · {subtitulo}"
    try:
        foto, logo, fondo = await fotos.descargar_varias(
            [getattr(nativo, "icon", None), ctx.foto_bot, fondo_de_perfil(nativo)])
        imagen = await asyncio.to_thread(tarjeta_perfil, DatosPerfil(
            nombre, foto, getattr(nativo, "level", None), datos, subtitulo, fondo), logo)
    except Exception:
        return texto
    return Respuesta(textos.PIE_PERFIL.format(nombre=nombre), imagen=imagen, respaldo=texto)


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


def _perfil_texto(usuario, nativo, pareja=None) -> str:
    """La ficha escrita, como antes de las tarjetas."""
    filas = []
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
        if usuario.titulo in reglas_economia.TIENDA:
            filas.insert(0, (textos.ETIQUETA_TITULO, reglas_economia.TIENDA[usuario.titulo].nombre))
        if usuario.mascota in reglas_economia.TIENDA:
            filas.append((textos.ETIQUETA_MASCOTA, reglas_economia.TIENDA[usuario.mascota].nombre))
    if pareja is not None:
        filas.append((textos.ETIQUETA_PAREJA, textos.nombre(pareja.pareja_nick)
                      + " desde el " + fecha(pareja.desde)))

    nombre = (usuario and usuario.nickname) or getattr(nativo, "nickname", None)
    return textos.perfil(textos.nombre(nombre), filas)


@comando("top")
async def _top_general(ctx: Contexto):
    """!top o !top semana: el tipo va detrás, separado por un espacio."""
    tipo = ranking.TIPOS.get(ctx.args[0].lower() if ctx.args else "")
    if tipo is None:
        return textos.TOP_AYUDA
    return await _top(ctx, tipo)


def _registrar_top(nombre: str) -> None:
    """!top-rep, !top-actividad...: cada ranking con su propio comando."""
    tipo = ranking.TIPOS[nombre]

    async def accion(ctx: Contexto):
        return await _top(ctx, tipo)

    comando(f"top-{nombre}")(accion)


for _nombre in ranking.COMANDOS_TOP:
    _registrar_top(_nombre)


async def _top(ctx: Contexto, tipo: str):

    #cada puesto: (nombre, texto para la versión escrita, número y unidad para la tarjeta,
    #enlace de la foto o, si no se sabe, el ID del usuario para buscarla)
    puestos = []
    if tipo in ranking.NATIVOS:
        try:
            nativos = await ranking.ranking_nativo(ctx.sub_client, ctx.com_id, ranking.NATIVOS[tipo])
        except Exception:
            return textos.TOP_ERROR
        for p in nativos:
            if tipo == "reputacion":
                texto = textos.TOP_FILA_NATIVA.format(valor=redondeado(p.valor), nivel=p.nivel or "?")
                numero, unidad = redondeado(p.valor), "rep"
            elif tipo == "check":
                texto = textos.TOP_FILA_CHECKIN.format(dias=p.checkin, nivel=p.nivel or "?")
                numero, unidad = str(p.checkin), "días"
            else:
                #en el ranking del día y la semana AltAmino ordena por actividad, pero solo manda
                #la reputación total, así que ahí enseño solo el nivel para no confundir
                texto = textos.TOP_FILA_ACTIVIDAD.format(nivel=p.nivel or "?")
                numero, unidad = f"nivel {p.nivel or '?'}", ""
            puestos.append((p.nombre, texto, numero, unidad, p.foto, None))
    else:
        columna, plantilla, unidad = {
            "trivia": ("aciertos_trivia", textos.TOP_FILA_TRIVIA, "aciertos"),
            "gracias": ("gracias", textos.TOP_FILA_GRACIAS, "gracias"),
            "esmeraldas": ("esmeraldas", textos.TOP_FILA_ESMERALDAS, "esmeraldas"),
        }.get(tipo, ("mensajes", textos.TOP_FILA_MENSAJES, "mensajes"))
        for u in ctx.db.mejores(ctx.com_id, columna, ranking.PUESTOS):
            cifra = redondeado(getattr(u, columna))
            puestos.append((u.nickname, plantilla.format(valor=cifra), cifra, unidad, None, u.user_id))

    if not puestos:
        return textos.TOP_VACIO
    texto = textos.top(textos.TOP_SUBTITULOS[tipo], [(textos.nombre(p[0]), p[1]) for p in puestos])
    if not ctx.tarjetas or "texto" in (a.lower() for a in ctx.args):
        return texto

    try:
        enlaces = [p[4] for p in puestos]
        #en los rankings propios la base de datos no guarda la foto: se pide a AltAmino
        faltan = [i for i, p in enumerate(puestos) if p[4] is None and p[5]]
        if faltan and ctx.sub_client is not None:
            perfiles = await asyncio.gather(
                *(ctx.sub_client.get_user_info(puestos[i][5]) for i in faltan), return_exceptions=True)
            for i, perfil in zip(faltan, perfiles, strict=True):
                if not isinstance(perfil, BaseException):
                    enlaces[i] = getattr(perfil, "icon", None)
        *fotos_puestos, logo = await fotos.descargar_varias([*enlaces, ctx.foto_bot])
        filas = [FilaTop(textos.nombre(p[0]), p[2], p[3], foto)
                 for p, foto in zip(puestos, fotos_puestos, strict=True)]
        subtitulo = textos.TOP_SUBTITULOS[tipo]
        imagen = await asyncio.to_thread(tarjeta_top, textos.TITULO_TOP,
                                         subtitulo[:1].upper() + subtitulo[1:], filas, logo)
    except Exception:
        return texto
    return Respuesta(textos.PIE_TOP.format(subtitulo=textos.TOP_SUBTITULOS[tipo]), imagen=imagen,
                     respaldo=texto)


#agradecimientos entre miembros
MAX_GRACIAS_AL_DIA = 3


@comando("gracias")
async def _gracias(ctx: Contexto) -> str:
    if not ctx.menciones:
        return textos.GRACIAS_FORMATO
    para = ctx.menciones[0]
    if para == ctx.autor_id:
        return textos.GRACIAS_A_TI_MISMO
    if ctx.bot_id and para == ctx.bot_id:
        return textos.GRACIAS_AL_BOT
    hoy = tiempo.hoy().isoformat()
    dadas = ctx.db.gracias_dadas_hoy(ctx.com_id, ctx.autor_id, hoy)
    if para in dadas:
        return textos.GRACIAS_REPETIDAS
    if len(dadas) >= MAX_GRACIAS_AL_DIA:
        return textos.GRACIAS_LIMITE.format(maximo=MAX_GRACIAS_AL_DIA)
    nick = await nick_de(ctx, para)
    total = ctx.db.dar_gracias(ctx.com_id, ctx.autor_id, para, nick, hoy)
    if total is None:
        return textos.GRACIAS_REPETIDAS
    return textos.GRACIAS_OK.format(para=textos.nombre(nick), de=textos.nombre(ctx.autor_nick),
                                    total=total, puntos="punto" if total == 1 else "puntos")


#!rep es lo que se usa en otros bots: hace lo mismo
COMANDOS["rep"] = COMANDOS["gracias"]


#cumpleaños
@comando("cumple")
def _cumple(ctx: Contexto) -> str:
    if not ctx.args:
        guardado = ctx.db.cumple(ctx.com_id, ctx.autor_id)
        if guardado is None:
            return textos.CUMPLE_FORMATO
        return textos.CUMPLE_TUYO.format(fecha=cumpleanos.escribir_fecha(guardado.dia, guardado.mes))
    if ctx.args[0].lower() in ("borrar", "quitar"):
        if ctx.db.borrar_cumple(ctx.com_id, ctx.autor_id):
            return textos.CUMPLE_BORRADO
        return textos.CUMPLE_NO_HAY
    fecha = cumpleanos.leer_fecha(ctx.args[0])
    if fecha is None:
        return textos.CUMPLE_FORMATO
    dia, mes = fecha
    ctx.db.guardar_cumple(ctx.com_id, ctx.autor_id, ctx.autor_nick, dia, mes, ctx.chat_id)
    return textos.CUMPLE_OK.format(fecha=cumpleanos.escribir_fecha(dia, mes))


@comando("cumples")
def _cumples(ctx: Contexto) -> str:
    hoy = tiempo.hoy()
    cerca = cumpleanos.proximos(ctx.db.cumples(ctx.com_id), hoy)
    if not cerca:
        return textos.CUMPLES_VACIO
    return textos.cumples([(textos.nombre(c.nickname), cumpleanos.cuando(faltan, hoy))
                           for c, faltan in cerca])


def felicitacion(cumple) -> Respuesta:
    """El mensaje del día del cumpleaños, mencionando a quien cumple."""
    return Respuesta(textos.felicitacion(textos.nombre(cumple.nickname)), menciones=[cumple.user_id])


#llevar a Bigotes a otros chats
MAX_CHATS = 20
#tipos de chat de AltAmino: 0 privado, 1 de grupo, 2 público
CHAT_PUBLICO = 2
#tipo de objeto de AltAmino que es un chat, en los enlaces
OBJETO_CHAT = 12


async def _mis_chats(ctx: Contexto) -> list[str]:
    """IDs de los chats donde está Bigotes."""
    return [c["threadId"] for c in await api.chats_del_bot(ctx.sub_client, ctx.com_id)]


@comando("unete")
async def _unete(ctx: Contexto) -> str:
    if not ctx.args:
        return textos.UNETE_FORMATO
    if ctx.cliente is None or ctx.sub_client is None:
        return textos.UNETE_ERROR
    enlace = ctx.args[0]
    try:
        info = await ctx.cliente.get_from_link(enlace)
    except Exception:
        return textos.UNETE_NO_ES_CHAT
    if getattr(info, "objectType", None) != OBJETO_CHAT or not getattr(info, "objectId", None):
        return textos.UNETE_NO_ES_CHAT
    if str(getattr(info, "comId", "")) != str(ctx.com_id):
        return textos.UNETE_OTRA_COMUNIDAD
    chat_id = info.objectId
    if chat_id == ctx.chat_id:
        return textos.UNETE_YA_ESTOY
    try:
        chat = await ctx.sub_client.get_chat(chat_id)
        if getattr(chat, "type", None) != CHAT_PUBLICO:
            return textos.UNETE_NO_PUBLICO
        mis_chats = await _mis_chats(ctx)
        if chat_id in mis_chats:
            return textos.UNETE_YA_ESTOY
        if len(mis_chats) >= MAX_CHATS:
            return textos.UNETE_LLENO.format(maximo=MAX_CHATS)
        await ctx.sub_client.join_chat(chat_id)
    except Exception:
        return textos.UNETE_ERROR
    titulo = getattr(chat, "title", None) or "ese chat"
    if ctx.enviar_a is not None:
        try:
            await ctx.enviar_a(chat_id, textos.SALUDO_UNETE.format(nombre=textos.nombre(ctx.autor_nick)))
        except Exception:
            pass
    return textos.UNETE_OK.format(titulo=titulo)
