"""Roleplay (abrazos, regalos...), bloqueos y matrimonio."""

import random

from bot import datos, textos
from bot.comandos.base import (
    Contexto,
    Respuesta,
    comando,
    nick_de,
    pendiente,
)

#las frases están en roleplay.json de cada tema. {de} es quien escribe el comando y {para} la
#mención de la otra persona (ya con su @); cada acción tiene varias frases y se elige una al azar.
#Los comandos (!abrazar, !bailar...) son las acciones del tema de siempre; otro tema pone sus
#propias frases para ellas, y si le falta alguna, se usan las de siempre
_DATOS = datos.cargar("roleplay")
#acciones con otra persona: !abrazar @alguien
CON_MENCION = {k: (v["descripcion"], v["frases"]) for k, v in _DATOS["con_mencion"].items()}
#acciones de uno mismo: !bailar (!minar y !pescar se guardan para la economía)
SIN_MENCION = {k: (v["descripcion"], v["frases"]) for k, v in _DATOS["sin_mencion"].items()}
#lo que dice Bigotes si le hacen roleplay a él
A_BIGOTES = _DATOS["a_bigotes"]


def frases(tipo: str, nombre: str | None, carpeta: str | None) -> list[str]:
    """Las frases de una acción («con_mencion» o «sin_mencion») en el tema de la comunidad, o
    las de Bigotes («a_bigotes», sin nombre)."""
    del_tema = datos.cargar("roleplay", carpeta).get(tipo) or {}
    if nombre is None:
        return list(del_tema) or A_BIGOTES
    return list((del_tema.get(nombre) or {}).get("frases") or (CON_MENCION | SIN_MENCION)[nombre][1])


def acciones() -> list[str]:
    return [*CON_MENCION, *SIN_MENCION]


def _registrar_roleplay(nombre: str) -> None:
    """Cada acción del roleplay.json de Minecraft es un comando: !abrazar, !bailar..."""
    con_mencion = nombre in CON_MENCION

    async def accion(ctx: Contexto):
        de = textos.nombre(ctx.autor_nick)
        if not con_mencion:
            frase = random.choice(frases("sin_mencion", nombre, ctx.tema.carpeta))
            return textos.roleplay(frase.format(de=de))
        if not ctx.menciones:
            return textos.ROLEPLAY_FORMATO.format(comando=nombre)
        para = ctx.menciones[0]
        if para == ctx.autor_id:
            return textos.ROLEPLAY_A_TI_MISMO
        if ctx.bot_id and para == ctx.bot_id:
            return textos.roleplay(random.choice(frases("a_bigotes", None, ctx.tema.carpeta)).format(de=de))
        if ctx.db.roleplay_bloqueado(ctx.com_id, para, ctx.autor_id):
            return textos.ROLEPLAY_BLOQUEADO
        frase = random.choice(frases("con_mencion", nombre, ctx.tema.carpeta))
        nombre_para = textos.nombre(await nick_de(ctx, para))
        texto = textos.roleplay(frase.format(de=de, para=textos.mencion(nombre_para)))
        return Respuesta(texto, menciones=[para])

    comando(nombre, persona=con_mencion)(accion)


for _nombre in acciones():
    _registrar_roleplay(_nombre)


@comando("bloquear", persona=True)
async def _bloquear(ctx: Contexto) -> str:
    if not ctx.menciones or ctx.menciones[0] in (ctx.autor_id, ctx.bot_id):
        return textos.BLOQUEAR_FORMATO
    nick = textos.nombre(await nick_de(ctx, ctx.menciones[0]))
    ctx.db.bloquear_roleplay(ctx.com_id, ctx.autor_id, ctx.menciones[0])
    return textos.BLOQUEAR_OK.format(nombre=nick)


@comando("desbloquear", persona=True)
async def _desbloquear(ctx: Contexto) -> str:
    if not ctx.menciones:
        return textos.DESBLOQUEAR_FORMATO
    nick = textos.nombre(await nick_de(ctx, ctx.menciones[0]))
    if ctx.db.desbloquear_roleplay(ctx.com_id, ctx.autor_id, ctx.menciones[0]):
        return textos.DESBLOQUEAR_OK.format(nombre=nick)
    return textos.DESBLOQUEAR_NO.format(nombre=nick)


#matrimonio
@comando("casarse", persona=True)
async def _casarse(ctx: Contexto):
    if not ctx.menciones:
        return textos.CASARSE_FORMATO
    para = ctx.menciones[0]
    if para == ctx.autor_id:
        return textos.CASARSE_MISMO
    if ctx.bot_id and para == ctx.bot_id:
        return textos.CASARSE_BIGOTES
    if ctx.db.pareja(ctx.com_id, ctx.autor_id) is not None:
        return textos.CASARSE_YA_CASADO
    para_nick = await nick_de(ctx, para)
    if ctx.db.pareja(ctx.com_id, para) is not None:
        return textos.CASARSE_OTRO_CASADO.format(nombre=textos.nombre(para_nick))
    if ctx.propuestas is None:
        return None
    ctx.propuestas.proponer(ctx.com_id, ctx.autor_id, ctx.autor_nick, para, para_nick)
    return Respuesta(textos.propuesta(textos.nombre(ctx.autor_nick), textos.nombre(para_nick)),
                     menciones=[para])


#la boda va primero: dura poco y es lo más importante
@pendiente(1)
def _boda(ctx: Contexto, acepta: bool):
    """!aceptar o !rechazar una propuesta de matrimonio."""
    propuesta = ctx.propuestas.quitar(ctx.com_id, ctx.autor_id) if ctx.propuestas else None
    if propuesta is None:
        return None
    if not acepta:
        return Respuesta(textos.RECHAZO.format(de=textos.mencion(textos.nombre(propuesta.de_nick)),
                                               para=textos.nombre(ctx.autor_nick)),
                         menciones=[propuesta.de_id])
    de, para = textos.nombre(propuesta.de_nick), textos.nombre(ctx.autor_nick or propuesta.para_nick)
    #puede que mientras tanto uno de los dos se haya casado con otra persona
    if not ctx.db.casar(ctx.com_id, propuesta.de_id, propuesta.de_nick, ctx.autor_id,
                        ctx.autor_nick or propuesta.para_nick):
        return textos.CASARSE_LLEGO_TARDE
    return Respuesta(textos.boda(de, para), menciones=[propuesta.de_id])


@comando("divorcio")
def _divorcio(ctx: Contexto) -> str:
    pareja = ctx.db.divorciar(ctx.com_id, ctx.autor_id)
    if pareja is None:
        return textos.DIVORCIO_NO
    return textos.DIVORCIO_OK.format(pareja=textos.nombre(pareja.pareja_nick))
