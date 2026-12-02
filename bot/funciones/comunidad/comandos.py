"""Perfil, rankings, agradecimientos, cumpleaños, reglas y llevar a Bigotes a otros chats."""


from bot import textos
from bot.amino import api
from bot.comandos.base import (
    COMANDOS,
    Contexto,
    Respuesta,
    comando,
    nick_de,
    objetivo_perfil,
    redondeado,
    tarjeta_ranking,
)
from bot.funciones.coleccion import coleccion
from bot.funciones.comunidad import cumpleanos, equipo, logros, normas, ranking
from bot.funciones.jefes import jefes
from bot.funciones.staff import chats
from bot.nucleo import tiempo


@comando("reglas")
def _reglas(ctx: Contexto) -> str:
    enlace = ctx.ajustes.valor("normas") if ctx.ajustes else ""
    return textos.reglas(normas.lista(ctx.db, ctx.com_id, ctx.tema.carpeta), enlace)


@comando("staff")
async def _staff(ctx: Contexto) -> str:
    if ctx.sub_client is None:
        return textos.STAFF_DESCONOCIDO
    actual = await equipo.actual(ctx.sub_client, ctx.com_id)
    return textos.staff_actual(actual.lideres, actual.curadores)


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

    comando(f"top-{nombre}", requiere=ranking.REQUIERE_TOP.get(nombre))(accion)


for _nombre in ranking.COMANDOS_TOP:
    _registrar_top(_nombre)


async def _top(ctx: Contexto, tipo: str):

    #cada puesto: (nombre, texto para la versión escrita, número y unidad para la tarjeta,
    #enlace de la foto o, si no se sabe, el ID del usuario para buscarla)
    #cada puesto: (nick, texto, número, unidad, foto, user_id)
    puestos: list[tuple[str | None, str, str, str, str | None, str | None]] = []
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
    elif tipo in ("coleccion", "jefes"):
        mejores, plantilla, unidad = {
            "coleccion": (coleccion.mejores, textos.TOP_FILA_COLECCION, "mobs"),
            "jefes": (jefes.vencidos, textos.TOP_FILA_JEFES, "jefes"),
        }[tipo]
        for user_id, nick, cuantos in mejores(ctx.db, ctx.com_id, ranking.PUESTOS):
            puestos.append((nick, plantilla.format(valor=cuantos), str(cuantos), unidad, None, user_id))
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
        imagen = await tarjeta_ranking(ctx.sub_client, ctx.foto_bot, textos.TITULO_TOP, textos.TOP_SUBTITULOS[tipo],
                                       [(p[0], p[2], p[3], p[4], p[5]) for p in puestos])
    except Exception:
        return texto
    return Respuesta(textos.PIE_TOP.format(subtitulo=textos.TOP_SUBTITULOS[tipo]), imagen=imagen,
                     respaldo=texto)


#agradecimientos entre miembros
MAX_GRACIAS_AL_DIA = 3


@comando("gracias", persona=True)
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


#llevar a Bigotes a otros chats: como mucho en tantos públicos (los privados no cuentan;
#si se llena, el staff le saca de los más parados con !chats limpiar)
MAX_CHATS = 100
#tipos de chat de AltAmino: 0 privado, 1 de grupo, 2 público
CHAT_PRIVADO, CHAT_GRUPO, CHAT_PUBLICO = api.CHAT_PRIVADO, api.CHAT_GRUPO, api.CHAT_PUBLICO
#los que cuentan para el máximo: solo los públicos (los de grupo también son privados: solo se
#entra por invitación)
TIPOS_CON_LIMITE = (CHAT_PUBLICO,)
#tipo de objeto de AltAmino que es un chat, en los enlaces
OBJETO_CHAT = 12
#membershipStatus de AltAmino en un chat: 1 si Bigotes ya es miembro
MIEMBRO = 1
#chats en los que entra si alguien le invita desde la app (con !unete, solo públicos)
TIPOS_INVITACION = (CHAT_PRIVADO, CHAT_GRUPO, CHAT_PUBLICO)


async def entrar_en_chat(sub_client, com_id, chat_id: str,
                         tipos: tuple[int, ...]) -> tuple[str | None, str, int | None]:
    """Bigotes entra en un chat de la comunidad si es de uno de esos tipos y, si cuenta para el
    máximo, no ha llegado a él. Devuelve (None si entró o el texto de por qué no, el título del
    chat, su tipo). Lo usan !unete y las invitaciones de la app."""
    try:
        chat = await sub_client.get_chat(chat_id)
        datos = getattr(chat, "data", None)
        titulo = getattr(chat, "title", None) or (chats.nombre(datos) if isinstance(datos, dict) else "ese chat")
        tipo = getattr(chat, "type", None)
        if tipo not in tipos:
            return textos.UNETE_NO_PUBLICO, titulo, tipo
        mis_chats = await api.chats_del_bot(sub_client, com_id)
        #un chat al que le han invitado ya sale en su lista, pero pendiente de aceptar: solo está
        #dentro si AltAmino dice que es miembro (si no lo dice, vale la lista)
        miembro = getattr(chat, "membershipStatus", None)
        if miembro == MIEMBRO or (miembro is None and chat_id in {c["threadId"] for c in mis_chats}):
            return textos.UNETE_YA_ESTOY, titulo, tipo
        con_limite = [c for c in mis_chats if c.get("type") in TIPOS_CON_LIMITE]
        if tipo in TIPOS_CON_LIMITE and len(con_limite) >= MAX_CHATS:
            return textos.UNETE_LLENO.format(maximo=MAX_CHATS), titulo, tipo
        await sub_client.join_chat(chat_id)
    except Exception:
        return textos.UNETE_ERROR, "ese chat", None
    return None, titulo, tipo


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
    fallo, titulo, _ = await entrar_en_chat(ctx.sub_client, ctx.com_id, chat_id, (CHAT_PUBLICO,))
    if fallo:
        return fallo
    if ctx.enviar_a is not None:
        try:
            await ctx.enviar_a(chat_id, textos.SALUDO_UNETE.format(nombre=textos.nombre(ctx.autor_nick)))
        except Exception:
            pass
    return textos.UNETE_OK.format(titulo=titulo)


#logros
@comando("logros", persona=True)
async def _logros(ctx: Contexto) -> str:
    user_id = objetivo_perfil(ctx.menciones, ctx.autor_id)
    if ctx.bot_id and user_id == ctx.bot_id:
        return textos.LOGROS_BIGOTES
    nombre = textos.nombre(ctx.autor_nick if user_id == ctx.autor_id else await nick_de(ctx, user_id))
    tiene = logros.conseguidos(ctx.db, ctx.com_id, user_id)
    return textos.lista_logros(nombre, [(lg.nombre, lg.descripcion, lg.clave in tiene) for lg in logros.catalogo()])
