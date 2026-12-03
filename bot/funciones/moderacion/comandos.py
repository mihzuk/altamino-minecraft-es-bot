"""Moderación automática: el chat donde avisa el automod, el historial y las listas del automod.

Lo manual (reportar, avisar, sancionar, banear) se hace desde el menú de moderación de AltAmino;
Bigotes se encarga de vigilar a todas horas.

El automod y el anti-raid no son comandos: los mira bot/amino/eventos/moderacion.py en cada mensaje y en
cada vuelta del vigilante, con las reglas de bot/funciones/moderacion/moderacion.py.
"""

from bot import textos
from bot.comandos.base import Contexto, comando, fecha, nick_de
from bot.funciones.moderacion import botlog, moderacion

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



#el registro de mensajes borrados: usa el mismo chat que !modlog
@comando("botlog", solo_staff=True)
async def _botlog(ctx: Contexto) -> str:
    if ctx.ajustes is None:
        return textos.BOTLOG_USO
    accion = ctx.args[0].lower() if ctx.args else ""
    if accion in AQUI and len(ctx.args) == 1:
        moderacion.poner_chat_modlog(ctx.db, ctx.com_id, ctx.chat_id)
        ctx.ajustes.poner("botlog", "si")
        return textos.BOTLOG_PUESTO.format(horas=botlog.horas(ctx.ajustes.valor("botlog-horas")))
    if accion in ("apagar", "no") and len(ctx.args) == 1:
        ctx.ajustes.poner("botlog", "no")
        botlog.borrar_todo(ctx.db, ctx.com_id)
        return textos.BOTLOG_APAGADO
    if accion == "horas":
        if len(ctx.args) != 2 or not ctx.args[1].isdigit() or not 1 <= int(ctx.args[1]) <= botlog.HORAS_MAXIMAS:
            return textos.BOTLOG_HORAS_FORMATO
        horas = int(ctx.args[1])
        ctx.ajustes.poner("botlog-horas", str(horas))
        botlog.limpiar(ctx.db, ctx.com_id, horas, ctx.db.ahora())
        return textos.BOTLOG_HORAS.format(horas=horas)
    if accion:
        return textos.BOTLOG_USO
    chat_id = moderacion.chat_modlog(ctx.db, ctx.com_id)
    return textos.botlog_estado(
        ctx.ajustes.si("botlog"), await titulo_chat(ctx, chat_id) if chat_id else None,
        botlog.horas(ctx.ajustes.valor("botlog-horas")), *botlog.cuantos(ctx.db, ctx.com_id))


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
    detalles = [(fecha(f["cuando"]), f["tipo"], f["motivo"]) for f in filas]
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
