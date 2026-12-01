"""Herramientas del staff: estado, estadísticas, borrados, novedades, mantenimiento y salir de un
chat."""

import asyncio
import time

from bot import textos
from bot.amino import api
from bot.comandos.base import (
    Contexto,
    comando,
    duracion,
    miles,
)
from bot.comandos.comunidad import MAX_CHATS
from bot.nucleo import tiempo
from bot.nucleo.ajustes import AJUSTES
from bot.sistemas import chats as chats_mod
from bot.sistemas import checkin, estadisticas, mantenimiento, normas
from bot.sistemas.borrados import MENSAJES_HISTORIAL


@comando("monedas", solo_staff=True)
async def _monedas(ctx: Contexto) -> str:
    """Las monedas de AltAmino de Bigotes y lo que le tocó hoy en la lotería del check-in."""
    if ctx.sub_client is None:
        return textos.MONEDAS_ERROR
    try:
        total = checkin.total_monedas(await api.monedero(ctx.sub_client))
    except Exception:
        return textos.MONEDAS_ERROR
    if total is None:
        return textos.MONEDAS_ERROR
    return textos.monedas_bigotes(f"{total:g}", checkin.loteria_de_hoy(ctx.db, ctx.com_id))


@comando("estadisticas", solo_staff=True)
def _estadisticas(ctx: Contexto) -> str:
    """Cómo va la comunidad esta semana, comparada con la anterior."""
    e = estadisticas.calcular(ctx.db, ctx.com_id)
    return textos.estadisticas(
        miles(e.mensajes), e.cambio(e.mensajes, e.mensajes_antes), miles(e.personas),
        e.cambio(e.personas, e.personas_antes), miles(e.nuevos), e.hora_punta,
        [(textos.nombre(n), miles(m)) for n, m in e.activos], miles(e.esmeraldas), e.jefes_vencidos,
        e.jefes_escapados, miles(e.mobs), e.clanes)


@comando("estado", solo_staff=True)
def _estado(ctx: Contexto) -> str:
    return textos.ESTADO.format(
        tiempo=duracion(time.time() - ctx.encendido_desde),
        comandos=ctx.comandos_respondidos,
        usuarios=ctx.db.contar_usuarios(ctx.com_id),
    )


@comando("borrados", solo_staff=True)
async def _borrados(ctx: Contexto) -> str:
    #!borrados 10 muestra 10; sin número, 5; como mucho 15
    cantidad = 5
    if ctx.args and ctx.args[0].isdigit():
        cantidad = max(1, min(int(ctx.args[0]), 15))
    if ctx.borrados is None:
        return textos.BORRADOS_VACIO
    #AltAmino no avisa de los borrados: miro el historial para encontrarlos
    if ctx.sub_client is not None:
        try:
            mensajes = await api.historial(ctx.sub_client, ctx.com_id, ctx.chat_id, MENSAJES_HISTORIAL)
            ctx.borrados.revisar_historial(ctx.chat_id, mensajes)
        except Exception:
            #si falla, enseño los que ya tuviera
            pass
    borrados = ctx.borrados.ultimos(ctx.chat_id, cantidad)
    if not borrados:
        return textos.BORRADOS_VACIO
    filas = []
    for b in borrados:
        hora = tiempo.fecha(b.hora, "%H:%M")
        marca = textos.MARCA_MODERACION if b.por_moderacion else ""
        filas.append((f"{hora} {b.autor}{marca}", b.texto))
    return textos.borrados(len(filas), filas)


#pausa entre salir de un chat y el siguiente, para no saturar AltAmino
PAUSA_AL_SALIR = 1.0


@comando("chats", solo_staff=True)
async def _chats(ctx: Contexto):
    """!chats: dónde está Bigotes y los chats más parados. !chats limpiar 30: sale de los
    públicos y de grupo sin mensajes desde hace 30 días o más."""
    if ctx.sub_client is None:
        return textos.CHATS_ERROR
    try:
        todos = await api.chats_del_bot(ctx.sub_client, ctx.com_id)
    except Exception:
        return textos.CHATS_ERROR
    ahora = time.time()
    if not ctx.args or ctx.args[0].lower() != "limpiar":
        con_limite = sum(1 for c in todos if c.get("type") in chats_mod.TIPOS)
        lista = [(c.get("title") or "Sin título", d) for c, d in chats_mod.parados(todos, ahora)[:10]]
        return textos.lista_chats(con_limite, MAX_CHATS, len(todos) - con_limite, lista)
    dias = chats_mod.DIAS_POR_DEFECTO
    if len(ctx.args) > 1:
        if not ctx.args[1].isdigit():
            return textos.CHATS_FORMATO
        dias = max(chats_mod.DIAS_MINIMO, int(ctx.args[1]))
    salir = chats_mod.para_limpiar(todos, ahora, dias, chats_mod.protegidos(ctx.db, ctx.chat_id))
    hechos = []
    for i, chat in enumerate(salir):
        if i:
            await asyncio.sleep(PAUSA_AL_SALIR)
        try:
            await ctx.sub_client.leave_chat(chat["threadId"])
            hechos.append(chat.get("title") or "Sin título")
        except Exception:
            continue
    return textos.chats_limpiados(dias, hechos)


@comando("salir", mira_staff=True)
async def _salir(ctx: Contexto):
    if ctx.sub_client is None:
        return textos.UNETE_ERROR
    #solo el staff o el anfitrión del chat
    if not ctx.es_staff:
        try:
            chat = await ctx.sub_client.get_chat(ctx.chat_id)
            anfitrion = getattr(getattr(chat, "author", None), "userId", None)
        except Exception:
            anfitrion = None
        if anfitrion != ctx.autor_id:
            return textos.SALIR_NO
    if ctx.enviar_a is not None:
        try:
            await ctx.enviar_a(ctx.chat_id, textos.DESPEDIDA_SALIR)
        except Exception:
            pass
    try:
        await ctx.sub_client.leave_chat(ctx.chat_id)
    except Exception:
        return textos.SALIR_ERROR
    return None


#clave de ajustes donde se guarda el chat de avisos de cada comunidad
CLAVE_NOVEDADES = "novedades_chat:"


@comando("novedades", solo_staff=True)
def _novedades(ctx: Contexto) -> str:
    clave = CLAVE_NOVEDADES + str(ctx.com_id)
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion in ("aqui", "aquí"):
        ctx.db.guardar_ajuste(clave, ctx.chat_id)
        return textos.NOVEDADES_OK
    if opcion in ("no", "quitar"):
        ctx.db.guardar_ajuste(clave, None)
        return textos.NOVEDADES_QUITADAS
    if ctx.db.ajuste(clave) == ctx.chat_id:
        return textos.NOVEDADES_AQUI
    return textos.NOVEDADES_FORMATO


@comando("mantenimiento", solo_staff=True)
async def _mantenimiento(ctx: Contexto):
    if ctx.apagar is None or ctx.sub_client is None or ctx.enviar_a is None or not ctx.bot_id:
        return textos.MANTENIMIENTO_ERROR
    motivo = " ".join(ctx.args).strip()[:100] or textos.MOTIVO_POR_DEFECTO
    try:
        chats = await mantenimiento.irse(ctx.db, ctx.sub_client, ctx.com_id, ctx.bot_id, motivo,
                                         ctx.enviar_a)
    except Exception:
        return textos.MANTENIMIENTO_ERROR
    #se apaga un poco después, para que los avisos lleguen a salir
    asyncio.get_running_loop().call_later(mantenimiento.ESPERA_APAGADO, ctx.apagar)
    #si el comando se escribió en un chat donde no avisó (uno privado), se responde ahí
    if ctx.chat_id not in chats:
        return textos.MANTENIMIENTO_OK.format(chats=len(chats))
    return None


@comando("config", solo_staff=True)
def _config(ctx: Contexto) -> str:
    """!config: los ajustes. !config clave valor: cambiar uno. !config clave quitar: volver al de antes."""
    if ctx.ajustes is None:
        return textos.CONFIG_ERROR
    if not ctx.args:
        filas = [(clave, ctx.ajustes.valor(clave) or "(sin poner)", ajuste.descripcion)
                 for clave, ajuste in AJUSTES.items()]
        return textos.config_lista(filas)
    clave = ctx.args[0].lower()
    if clave not in AJUSTES:
        return textos.CONFIG_NO_EXISTE.format(clave=clave)
    if len(ctx.args) == 1:
        return textos.CONFIG_UNO.format(clave=clave, valor=ctx.ajustes.valor(clave) or "(sin poner)",
                                        descripcion=AJUSTES[clave].descripcion)
    if ctx.args[1].lower() == "quitar":
        ctx.ajustes.quitar(clave)
        nuevo = ctx.ajustes.valor(clave)
    else:
        nuevo = ctx.ajustes.poner(clave, " ".join(ctx.args[1:]))
        if nuevo is None:
            return textos.CONFIG_VALOR_MALO.format(clave=clave, tipo=textos.CONFIG_TIPOS[AJUSTES[clave].tipo])
    #la zona horaria se aplica en el momento
    if clave == "zona-horaria":
        tiempo.usar_zona(ctx.ajustes.valor(clave))
    return textos.CONFIG_OK.format(clave=clave, valor=nuevo or "(sin poner)")


@comando("regla", solo_staff=True)
def _regla(ctx: Contexto) -> str:
    """!regla añadir texto, !regla quitar 2 o !regla restaurar."""
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion in ("añadir", "anadir", "poner", "nueva"):
        if not normas.anadir(ctx.db, " ".join(ctx.args[1:])):
            return textos.REGLA_NO_ANADIDA
        return textos.REGLA_ANADIDA.format(total=len(normas.lista(ctx.db)))
    if opcion in ("quitar", "borrar"):
        if len(ctx.args) < 2 or not ctx.args[1].isdigit():
            return textos.REGLA_FORMATO
        quitada = normas.quitar(ctx.db, int(ctx.args[1]))
        return textos.REGLA_QUITADA.format(texto=quitada) if quitada else textos.REGLA_NO_EXISTE
    if opcion == "restaurar":
        normas.restaurar(ctx.db)
        return textos.REGLAS_RESTAURADAS
    return textos.REGLA_FORMATO
