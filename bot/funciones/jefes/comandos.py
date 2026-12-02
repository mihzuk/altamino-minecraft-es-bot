"""Comandos de los jefes (!jefe, !atacar) y los anuncios que manda el vigilante (cuando aparece
un jefe, el resumen de los golpes y cuando se escapa). La lógica está en bot/funciones/jefes/jefes.py.
"""

import asyncio

from bot import textos
from bot.amino import fotos
from bot.comandos.base import Contexto, Respuesta, comando, miles
from bot.dibujo.jefes import DatosJefe, tarjeta_jefe
from bot.funciones.coleccion import coleccion
from bot.funciones.jefes import jefes
from bot.funciones.jefes.jefes import Aparicion, Cansado, Combate, Huida, Resumen, Victoria
from bot.nucleo.tiempo import escribir_duracion

#cuántos golpes se nombran en cada resumen (el resto, "y N más")
MAX_GOLPES_EN_RESUMEN = 8


async def _con_tarjeta(texto: str, pie: str, datos: DatosJefe, foto_bot: str | None, tarjetas: bool,
                       menciones: list[str] | None = None) -> Respuesta:
    if tarjetas:
        try:
            (logo,) = await fotos.descargar_varias([foto_bot])
            imagen = await asyncio.to_thread(tarjeta_jefe, datos, logo)
            return Respuesta(pie, menciones=menciones or [], imagen=imagen, respaldo=texto)
        except Exception:
            pass
    return Respuesta(texto, menciones=menciones or [])


def _minutos(combate: Combate, ahora: int) -> int:
    return max(1, (combate.termina - ahora + 59) // 60)


# ---------- !jefe ----------

@comando("jefe", mira_staff=True, requiere="jefes")
async def _jefe(ctx: Contexto):
    """!jefe: el de este chat. Staff: !jefe aquí, !jefe no y !jefe invocar (nombre)."""
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion in ("aqui", "aquí", "no", "invocar"):
        if not ctx.es_staff:
            return textos.SOLO_STAFF
        if opcion == "no":
            jefes.poner_chat(ctx.db, ctx.com_id, None)
            return textos.JEFES_QUITADO
        if opcion in ("aqui", "aquí"):
            jefes.poner_chat(ctx.db, ctx.com_id, ctx.chat_id)
            return textos.JEFES_AQUI.format(maximo=jefes.MAX_AL_DIA)
        return await _invocar(ctx)
    combate = jefes.activo(ctx.db, ctx.com_id, ctx.chat_id)
    if combate is None:
        return textos.JEFE_NINGUNO if jefes.chat(ctx.db, ctx.com_id) else textos.JEFE_SIN_CHAT
    mejores = [(textos.nombre(lu.nickname), miles(lu.dano)) for lu in jefes.luchadores(ctx.db, combate)[:3]]
    return textos.estado_jefe(combate.jefe.nombre, textos.barra_vida(combate.vida, combate.vida_max),
                              _minutos(combate, ctx.db.ahora()), mejores)


async def _invocar(ctx: Contexto):
    if jefes.activo(ctx.db, ctx.com_id, ctx.chat_id) is not None:
        return textos.JEFE_YA_HAY
    texto = " ".join(ctx.args[1:])
    jefe = jefes.buscar(texto, ctx.tema.carpeta) if texto else None
    if texto and jefe is None:
        return textos.JEFE_NO_EXISTE.format(jefes=", ".join(j.nombre for j in jefes.de_tema(ctx.tema.carpeta)))
    personas = ctx.actividad.personas(ctx.chat_id, 3600) if ctx.actividad else 0
    combate = jefes.aparecer(ctx.db, ctx.com_id, ctx.chat_id, personas, jefe, carpeta=ctx.tema.carpeta)
    return await anuncio(Aparicion(combate), ctx.foto_bot, ctx.tarjetas, ctx.db.ahora(), ctx.tema.clave)


# ---------- !atacar ----------

@comando("atacar", requiere="jefes")
async def _atacar(ctx: Contexto):
    combate = jefes.activo(ctx.db, ctx.com_id, ctx.chat_id)
    if combate is None:
        return textos.ATACAR_NADA
    golpe = jefes.atacar(ctx.db, combate, ctx.autor_id, ctx.autor_nick,
                         ctx.db.herramientas(ctx.com_id, ctx.autor_id))
    if isinstance(golpe, Cansado):
        if golpe.segundos <= 0:
            return None
        plantilla = textos.ATACAR_ATURDIDO if golpe.aturdido else textos.ATACAR_CANSADO
        return plantilla.format(cuando=escribir_duracion(golpe.segundos))
    if golpe.victoria is None:
        #los golpes se cuentan todos juntos cada poco (lo hace el vigilante), así no se llena el chat
        return None
    return await _anunciar_victoria(golpe.victoria, ctx.foto_bot, ctx.tarjetas, ctx.tema.clave)


async def _anunciar_victoria(victoria: Victoria, foto_bot: str | None, tarjetas: bool, tema: str):
    combate = victoria.combate
    nombres = {p.user_id: textos.nombre(p.nickname) for p in victoria.premios}
    filas = [(nombres[p.user_id], miles(p.dano), miles(p.esmeraldas)) for p in victoria.premios]
    mob = victoria.mob
    mob_texto = (textos.JEFE_MOB.format(nombre=nombres[victoria.mejor], mob=mob.mob.nombre,
                                        rareza=coleccion.RAREZAS[mob.mob.rareza].nombre.lower())
                 if mob else "")
    exclusivo = textos.JEFE_EXCLUSIVOS.get(combate.jefe.clave, "")
    texto = textos.victoria_jefe(combate.jefe.nombre, combate.jefe.vencido, filas,
                                 nombres[victoria.golpe_final],
                                 nombres[victoria.mejor], jefes.EXTRA_GOLPE_FINAL, jefes.EXTRA_MEJOR) + mob_texto + exclusivo
    pie = textos.PIE_VICTORIA.format(jefe=combate.jefe.nombre, personas=len(filas)) + mob_texto + exclusivo
    datos = DatosJefe(combate.jefe.nombre, combate.jefe.icono, combate.jefe.lugar, textos.TITULO_VENCIDO, 0,
                      combate.vida_max, [(n, textos.DANO.format(dano=d)) for n, d, _ in filas[:3]], tema=tema)
    return await _con_tarjeta(texto, pie, datos, foto_bot, tarjetas, [p.user_id for p in victoria.premios])


# ---------- los anuncios del vigilante ----------

async def anuncio(suceso, foto_bot: str | None, tarjetas: bool, ahora: int,
                  tema: str = "minecraft") -> Respuesta | str:
    """El mensaje de algo que ha pasado solo: un jefe que aparece, el resumen de los golpes o un
    jefe que se escapa."""
    combate = suceso.combate
    jefe = combate.jefe
    if isinstance(suceso, Aparicion):
        texto = textos.aparicion_jefe(jefe.aparece, jefe.nombre, miles(combate.vida_max), _minutos(combate, ahora))
        datos = DatosJefe(jefe.nombre, jefe.icono, jefe.lugar, textos.TITULO_APARECE, combate.vida_max,
                          combate.vida_max, pie=textos.PIE_TARJETA_JEFE.format(minutos=_minutos(combate, ahora)),
                          tema=tema)
        return await _con_tarjeta(texto, textos.PIE_APARECE.format(frase=jefe.aparece), datos, foto_bot, tarjetas)
    if isinstance(suceso, Resumen):
        golpes = [(textos.nombre(g.nickname), g.dano, g.critico) for g in suceso.golpes]
        contraataque = None
        if suceso.contraataque is not None:
            contraataque = (jefe.contraataque, [textos.nombre(n) for n in suceso.contraataque.aturdidos],
                            [textos.nombre(n) for n in suceso.contraataque.parados])
        return textos.resumen_jefe(jefe.nombre, golpes[:MAX_GOLPES_EN_RESUMEN],
                                   max(0, len(golpes) - MAX_GOLPES_EN_RESUMEN),
                                   textos.barra_vida(combate.vida, combate.vida_max), _minutos(combate, ahora),
                                   contraataque, escribir_duracion(jefes.ATURDIDO))
    if isinstance(suceso, Huida):
        return textos.huida_jefe(jefe.huye, len(suceso.luchadores))
    raise ValueError(f"suceso desconocido: {suceso!r}")
