"""Clanes: !clan (y sus opciones) y !clanes. La lógica está en bot/funciones/clanes/clanes.py."""

from bot import textos
from bot.comandos.base import Contexto, Respuesta, comando, miles, nick_de, pendiente
from bot.funciones.clanes import clanes
from bot.funciones.clanes.clanes import Clan
from bot.funciones.temporada import temporada


def _ficha(ctx: Contexto, clan: Clan) -> str:
    puntos = {c.id: total for c, total in clanes.clasificacion(ctx.db, ctx.com_id, cantidad=1000)}
    puesto = list(puntos).index(clan.id) + 1 if clan.id in puntos else None
    lider = None
    filas = []
    for m in clanes.miembros(ctx.db, clan):
        nombre = textos.nombre(m.nickname)
        if m.user_id == clan.lider_id:
            lider = nombre
        filas.append((nombre, miles(m.donado), m.user_id == clan.lider_id))
    falta = clan.para_subir
    return textos.ficha_clan(clan.nombre, lider or "?", clan.nivel, miles(clan.banco),
                             miles(falta) if falta is not None else None, len(filas), clan.plazas, filas,
                             miles(puntos.get(clan.id, 0)), puesto)


@comando("clan")
async def _clan(ctx: Contexto):
    opcion = ctx.args[0].lower() if ctx.args else ""
    acciones = {"crear": _crear, "invitar": _invitar, "salir": _salir, "expulsar": _expulsar, "donar": _donar}
    if opcion in acciones:
        return await acciones[opcion](ctx)
    #!clan o !clan @alguien: la ficha de su clan
    user_id = ctx.menciones[0] if ctx.menciones else ctx.autor_id
    clan = clanes.de(ctx.db, ctx.com_id, user_id)
    if clan is None:
        if user_id != ctx.autor_id:
            return textos.CLAN_OTRO_SIN.format(nombre=textos.nombre(await nick_de(ctx, user_id)))
        return textos.CLAN_SIN.format(precio=miles(clanes.PRECIO))
    return _ficha(ctx, clan)


async def _crear(ctx: Contexto) -> str:
    nombre = " ".join(ctx.args[1:])
    resultado = clanes.crear(ctx.db, ctx.com_id, ctx.autor_id, ctx.autor_nick, nombre)
    if isinstance(resultado, Clan):
        return textos.CLAN_CREADO.format(nombre=resultado.nombre, precio=miles(clanes.PRECIO))
    return textos.CLAN_NO_CREADO[resultado].format(precio=miles(clanes.PRECIO), minimo=clanes.LARGO_NOMBRE[0],
                                                    maximo=clanes.LARGO_NOMBRE[1], nombre=" ".join(nombre.split()),
                                                    tienes=miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))


async def _invitar(ctx: Contexto):
    clan = clanes.de(ctx.db, ctx.com_id, ctx.autor_id)
    if clan is None or clan.lider_id != ctx.autor_id:
        return textos.CLAN_SOLO_JEFE
    if not ctx.menciones or ctx.menciones[0] in (ctx.autor_id, ctx.bot_id):
        return textos.CLAN_INVITAR_FORMATO
    para = ctx.menciones[0]
    nick = await nick_de(ctx, para)
    fallo = clanes.invitar(ctx.db, clan, para)
    if fallo == "ya_tiene":
        return textos.CLAN_YA_TIENE_OTRO.format(nombre=textos.nombre(nick))
    if fallo == "lleno":
        return textos.CLAN_LLENO.format(plazas=clan.plazas)
    return Respuesta(textos.CLAN_INVITACION.format(de=textos.nombre(ctx.autor_nick), clan=clan.nombre,
                                                   para=textos.mencion(textos.nombre(nick)),
                                                   minutos=clanes.DURACION_INVITACION // 60),
                     menciones=[para])


async def _salir(ctx: Contexto) -> str:
    salida = clanes.salir(ctx.db, ctx.com_id, ctx.autor_id)
    if salida is None:
        return textos.CLAN_SIN.format(precio=miles(clanes.PRECIO))
    if salida.disuelto:
        return textos.CLAN_DISUELTO.format(clan=salida.clan.nombre)
    if salida.nuevo_lider is not None:
        return textos.CLAN_NUEVO_JEFE.format(clan=salida.clan.nombre, jefe=textos.nombre(salida.nuevo_lider.nickname))
    return textos.CLAN_SALIDA.format(clan=salida.clan.nombre)


async def _expulsar(ctx: Contexto) -> str:
    clan = clanes.de(ctx.db, ctx.com_id, ctx.autor_id)
    if clan is None or clan.lider_id != ctx.autor_id:
        return textos.CLAN_SOLO_JEFE
    if not ctx.menciones:
        return textos.CLAN_EXPULSAR_FORMATO
    if not clanes.expulsar(ctx.db, clan, ctx.menciones[0]):
        return textos.CLAN_NO_ES_DEL_CLAN
    return textos.CLAN_EXPULSADO.format(nombre=textos.nombre(await nick_de(ctx, ctx.menciones[0])), clan=clan.nombre)


async def _donar(ctx: Contexto) -> str:
    cantidad = int(ctx.args[1]) if len(ctx.args) > 1 and ctx.args[1].isdigit() else 0
    if cantidad <= 0:
        return textos.CLAN_DONAR_FORMATO
    antes = clanes.de(ctx.db, ctx.com_id, ctx.autor_id)
    if antes is None:
        return textos.CLAN_SIN.format(precio=miles(clanes.PRECIO))
    clan = clanes.donar(ctx.db, ctx.com_id, ctx.autor_id, cantidad)
    if clan is None:
        return textos.DAR_NO_TIENES.format(cosa="esmeraldas")
    texto = textos.CLAN_DONADO.format(nombre=textos.nombre(ctx.autor_nick), cantidad=miles(cantidad),
                                      clan=clan.nombre, banco=miles(clan.banco))
    if clan.nivel > antes.nivel:
        texto += "\n" + textos.CLAN_SUBE.format(clan=clan.nombre, nivel=clan.nivel, plazas=clan.plazas)
    return texto


@comando("clanes")
def _clanes(ctx: Contexto) -> str:
    clasif = clanes.clasificacion(ctx.db, ctx.com_id)
    if not clasif:
        return textos.CLANES_VACIO.format(precio=miles(clanes.PRECIO))
    return textos.clasificacion_clanes(temporada.nombre(temporada.actual()),
                                       [(c.nombre, c.nivel, miles(total)) for c, total in clasif],
                                       miles(clanes.PREMIO_MEJOR))


@pendiente(3)
def _responder_invitacion(ctx: Contexto, acepta: bool):
    clan = clanes.quitar_invitacion(ctx.db, ctx.com_id, ctx.autor_id)
    if clan is None:
        return None
    if not acepta:
        return textos.CLAN_INVITACION_NO.format(nombre=textos.nombre(ctx.autor_nick), clan=clan.nombre)
    fallo = clanes.unirse(ctx.db, clan, ctx.autor_id, ctx.autor_nick)
    if fallo == "ya_tiene":
        return textos.CLAN_YA_TIENES
    if fallo == "lleno":
        return textos.CLAN_LLENO.format(plazas=clan.plazas)
    return Respuesta(textos.CLAN_BIENVENIDA.format(nombre=textos.nombre(ctx.autor_nick), clan=clan.nombre),
                     menciones=[clan.lider_id])


def anuncio_ganador(clan: Clan, miembros: list[clanes.Miembro], temporada_: str) -> Respuesta:
    """El mejor clan de una temporada que acaba de terminar."""
    return Respuesta(textos.CLAN_GANADOR.format(clan=clan.nombre, temporada=temporada.nombre(temporada_),
                                                premio=miles(clanes.PREMIO_MEJOR),
                                                miembros=", ".join(textos.nombre(m.nickname) for m in miembros)),
                     menciones=[m.user_id for m in miembros])
