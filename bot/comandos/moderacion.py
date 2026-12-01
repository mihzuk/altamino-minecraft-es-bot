"""Moderación: el chat del staff, reportes, historial y las listas del automod.

El automod y el anti-raid no son comandos: los mira bot/amino/eventos.py en cada mensaje y en
cada vuelta del vigilante, con las reglas de bot/sistemas/moderacion.py.
"""

from bot import textos
from bot.comandos.base import Contexto, comando, fecha, nick_de
from bot.sistemas import moderacion

AQUI = ("aquí", "aqui")
ANADIR = ("añadir", "anadir", "agregar", "poner")
QUITAR = ("quitar", "borrar", "sacar")


async def titulo_chat(ctx: Contexto, chat_id: str | None) -> str:
    """El nombre de un chat para los avisos, o "un chat" si no se puede saber."""
    if not chat_id or ctx.sub_client is None:
        return "un chat"
    try:
        chat = await ctx.sub_client.get_chat(chat_id)
    except Exception:
        return "un chat"
    return getattr(chat, "title", None) or "un chat privado"


#el chat del staff
@comando("modlog", solo_staff=True)
async def _modlog(ctx: Contexto) -> str:
    accion = ctx.args[0].lower() if ctx.args else ""
    if accion in AQUI:
        moderacion.poner_chat_modlog(ctx.db, ctx.com_id, ctx.chat_id)
        return textos.MODLOG_PUESTO
    if accion == "no":
        moderacion.poner_chat_modlog(ctx.db, ctx.com_id, None)
        return textos.MODLOG_QUITADO
    chat_id = moderacion.chat_modlog(ctx.db, ctx.com_id)
    if not chat_id:
        return textos.MODLOG_NINGUNO
    return textos.MODLOG_ACTUAL.format(titulo=await titulo_chat(ctx, chat_id))


#reportes
@comando("reportar")
async def _reportar(ctx: Contexto) -> str:
    reportado = ctx.respondido
    if not reportado or not reportado.get("user_id"):
        return textos.REPORTAR_FORMATO
    if reportado["user_id"] == ctx.autor_id:
        return textos.REPORTAR_A_TI
    if ctx.bot_id and reportado["user_id"] == ctx.bot_id:
        return textos.REPORTAR_A_BIGOTES
    motivo = " ".join(ctx.args) or textos.MOTIVO_SIN_DECIR
    numero = moderacion.apuntar(ctx.db, ctx.com_id, reportado["user_id"], reportado.get("nickname"),
                                moderacion.REPORTE, motivo, reportado.get("texto"), ctx.autor_id,
                                ctx.autor_nick, ctx.chat_id)
    modlog = moderacion.chat_modlog(ctx.db, ctx.com_id)
    if not modlog or ctx.enviar_a is None:
        return textos.REPORTAR_SIN_MODLOG
    aviso = textos.aviso_reporte(numero, textos.nombre(ctx.autor_nick), textos.nombre(reportado.get("nickname")),
                                 await titulo_chat(ctx, ctx.chat_id), motivo, reportado.get("texto"))
    try:
        await ctx.enviar_a(modlog, aviso)
    except Exception:
        return textos.REPORTAR_SIN_MODLOG
    return textos.REPORTAR_OK


@comando("reportes", solo_staff=True)
def _reportes(ctx: Contexto) -> str:
    filas = moderacion.ultimos(ctx.db, ctx.com_id, moderacion.REPORTE)
    if not filas:
        return textos.REPORTES_VACIO
    return textos.lista_reportes([(f["id"], fecha(f["cuando"]), textos.nombre(f["por_nick"]),
                                   textos.nombre(f["nickname"]), f["motivo"]) for f in filas])


#historial de una persona
@comando("historial", solo_staff=True, persona=True)
async def _historial(ctx: Contexto) -> str:
    if not ctx.menciones:
        return textos.HISTORIAL_FORMATO
    user_id = ctx.menciones[0]
    filas = moderacion.historial(ctx.db, ctx.com_id, user_id)
    nombre = textos.nombre(filas[0]["nickname"] if filas else await nick_de(ctx, user_id))
    if not filas:
        return textos.HISTORIAL_VACIO.format(nombre=nombre)
    detalles = []
    for f in filas:
        detalle = f["motivo"]
        if f["tipo"] == moderacion.REPORTE:
            detalle += f" (de {textos.nombre(f['por_nick'])})"
        detalles.append((fecha(f["cuando"]), f["tipo"], detalle))
    return textos.historial(nombre, moderacion.cuentas(ctx.db, ctx.com_id, user_id), detalles)


#palabras prohibidas
@comando("filtro", solo_staff=True)
def _filtro(ctx: Contexto) -> str:
    if not ctx.args:
        palabras = moderacion.palabras_prohibidas(ctx.db, ctx.com_id)
        return textos.lista_filtro(palabras) if palabras else textos.FILTRO_VACIO
    accion, palabra = ctx.args[0].lower(), " ".join(ctx.args[1:]).lower()
    if not palabra or accion not in ANADIR + QUITAR:
        return textos.FILTRO_FORMATO
    if accion in ANADIR:
        nueva = moderacion.prohibir(ctx.db, ctx.com_id, palabra)
        return (textos.FILTRO_ANADIDA if nueva else textos.FILTRO_YA).format(palabra=palabra)
    quitada = moderacion.permitir_palabra(ctx.db, ctx.com_id, palabra)
    return (textos.FILTRO_QUITADA if quitada else textos.FILTRO_NO_ESTA).format(palabra=palabra)


#enlaces permitidos
@comando("enlaces", solo_staff=True)
def _enlaces(ctx: Contexto) -> str:
    if not ctx.args:
        return textos.lista_enlaces(list(moderacion.ENLACES_SIEMPRE),
                                    moderacion.sitios_permitidos(ctx.db, ctx.com_id))
    accion = ctx.args[0].lower()
    if len(ctx.args) < 2 or accion not in ("permitir", *ANADIR, *QUITAR):
        return textos.ENLACES_FORMATO
    sitio = moderacion.dominio_de(ctx.args[1]) or moderacion.dominio_de("https://" + ctx.args[1])
    if not sitio:
        return textos.ENLACES_NO_ES_SITIO
    if accion in QUITAR:
        quitado = moderacion.quitar_sitio(ctx.db, ctx.com_id, sitio)
        return (textos.ENLACES_QUITADO if quitado else textos.ENLACES_NO_ESTA).format(sitio=sitio)
    nuevo = moderacion.permitir_sitio(ctx.db, ctx.com_id, sitio)
    return (textos.ENLACES_PERMITIDO if nuevo else textos.ENLACES_YA).format(sitio=sitio)
