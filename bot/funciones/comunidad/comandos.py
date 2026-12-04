"""Perfil, rankings, agradecimientos, cumpleaños, reglas y llevar a Bigotes a otros chats."""
import logging

from bot import textos
from bot.amino import api, fotos
from bot.comandos.base import (
    COMANDOS,
    Contexto,
    Respuesta,
    comando,
    nick_de,
    objetivo_perfil,
    redondeado,
    tarjeta_ranking,
    tras_palabras,
)
from bot.dibujo import imagenes_blog
from bot.funciones.coleccion import coleccion
from bot.funciones.comunidad import (
    bienvenidas,
    cumpleanos,
    equipo,
    logros,
    normas,
    presentaciones,
    ranking,
)
from bot.funciones.cuenta import seguir
from bot.funciones.jefes import jefes
from bot.funciones.publicaciones import comandos as publicaciones
from bot.funciones.publicaciones import propias
from bot.funciones.staff import chats
from bot.funciones.utilidades import ia
from bot.nucleo import ajustes, tiempo

log = logging.getLogger(__name__)


@comando("presentacion", solo_staff=True)
async def _presentacion(ctx: Contexto) -> str | Respuesta:
    """!presentacion preparar enlace, publicar, ver o cancelar: crea un blog propio tras aprobación."""
    opcion = ctx.args[0].lower() if ctx.args else ""
    #Bigotes se presenta una sola vez en cada comunidad
    hecha = presentaciones.publicada(ctx.db, ctx.com_id)
    if hecha and opcion in ("preparar", "publicar"):
        return textos.PRESENTACION_YA_HECHA.format(enlace=_enlace_blog(ctx, hecha))
    if opcion == "preparar":
        return await _preparar_presentacion(ctx)
    if opcion == "publicar":
        return await _publicar_presentacion(ctx)
    if opcion == "ver":
        return await _ver_presentacion(ctx)
    if opcion == "cancelar":
        return _cancelar_presentacion(ctx)
    return textos.PRESENTACION_AYUDA


async def _preparar_presentacion(ctx: Contexto) -> str | Respuesta:
    if len(ctx.args) > 2:
        return textos.PRESENTACION_FORMATO
    #sin enlace, el del tag de presentación que puso el staff con !config tag-presentacion; vale
    #también solo el código (lo último del enlace)
    if len(ctx.args) == 2:
        enlace = ajustes.enlace_publicacion(ctx.args[1])
        if enlace is None:
            return textos.PRESENTACION_FORMATO
    else:
        enlace = ctx.ajustes.valor("tag-presentacion") if ctx.ajustes else ""
    if not enlace:
        return textos.PRESENTACION_SIN_TAG
    if ctx.cliente is None or ctx.sub_client is None:
        return textos.PRESENTACION_SIN_CONEXION
    if ctx.ia is None or ctx.ajustes is None or not ctx.ajustes.si("ia"):
        return textos.IA_APAGADA
    if not ctx.ia.disponible:
        return textos.IA_SIN_CLAVE
    try:
        guardado = presentaciones.cargar(ctx.db, ctx.com_id)
    except ValueError as error:
        log.error("No pude leer el borrador de presentación de %s: %s", ctx.com_id, error)
        return textos.PRESENTACION_BORRADOR_DANADO
    if guardado is not None:
        return textos.PRESENTACION_BORRADOR_EXISTE
    #cada vista previa gasta muchos tokens de la IA: unas pocas al día por comunidad
    hoy = tiempo.hoy().isoformat()
    if presentaciones.preparaciones_hoy(ctx.db, ctx.com_id, hoy) >= presentaciones.PREPARACIONES_AL_DIA:
        return textos.PRESENTACION_LIMITE.format(limite=presentaciones.PREPARACIONES_AL_DIA)

    try:
        info = await ctx.cliente.get_from_link(enlace)
    except Exception as error:
        log.warning("No pude resolver el enlace de presentación en %s: %s", ctx.com_id, error)
        return textos.PRESENTACION_ENLACE_ERROR
    if str(getattr(info, "comId", "")) != str(ctx.com_id):
        return textos.PRESENTACION_OTRA_COMUNIDAD
    blog_id = getattr(info, "objectId", None)
    if not blog_id:
        return textos.PRESENTACION_NO_ES_BLOG
    try:
        blog = await api.leer_blog(ctx.sub_client, ctx.com_id, str(blog_id))
    except Exception as error:
        log.warning("No pude leer la presentación %s en %s: %s", blog_id, ctx.com_id, error)
        return textos.PRESENTACION_LECTURA_ERROR
    if not isinstance(blog, dict):
        return textos.PRESENTACION_LECTURA_ERROR
    if str(blog.get("blogId", "")) != str(blog_id):
        return textos.PRESENTACION_NO_ES_BLOG
    blog_com_id = blog.get("ndcId") or blog.get("comId")
    if blog_com_id and str(blog_com_id) != str(ctx.com_id):
        return textos.PRESENTACION_OTRA_COMUNIDAD

    esquema = presentaciones.esquema_publicacion(blog.get("content") or "")
    if not esquema:
        return textos.PRESENTACION_SIN_TEXTO
    #cuenta desde que se pide a la IA, salga bien o mal: si no, reintentar saldría gratis
    presentaciones.sumar_preparacion(ctx.db, ctx.com_id, hoy)
    respuesta = await ia.charlar(
        ctx.db, ctx.ajustes, ctx.ia, ctx.com_id, ctx.chat_id, ctx.autor_id, None,
        "Plantilla del tag de presentación (sin las respuestas de nadie):\n" + esquema,
        instrucciones=presentaciones.INSTRUCCIONES_IA, recordar=False,
        max_tokens=presentaciones.MAXIMO_TOKENS_IA, maximo=presentaciones.MAXIMO_CONTENIDO + 200,
    )
    if respuesta is None:
        return textos.IA_APAGADA
    errores_ia = {
        textos.IA_SIN_CLAVE,
        textos.IA_LIMITE_GLOBAL,
        textos.IA_SATURADA,
        textos.IA_FALLO,
        textos.IA_LIMITE_PERSONA.format(
            limite=int(ctx.ajustes.numero("ia-limite")), nombre=textos.nombre(ctx.autor_nick)),
    }
    if respuesta in errores_ia:
        return respuesta
    generado = presentaciones.analizar_respuesta(respuesta)
    if generado is None:
        #el principio y el final, para ver en el registro qué escribió la IA en vez del formato
        log.warning("La IA no devolvió el blog de presentación con su formato (%s letras): %r ... %r",
                    len(respuesta), respuesta[:300], respuesta[-150:])
        return textos.PRESENTACION_IA_FORMATO
    titulo, contenido = generado
    #la estética de Amino y los hashtags que pide el tag
    contenido = presentaciones.vestir_blog(contenido, presentaciones.hashtags(blog.get("content") or ""),
                                           ctx.tema.separador)
    borrador = presentaciones.Borrador(titulo, contenido, str(blog_id))
    presentaciones.guardar(ctx.db, ctx.com_id, borrador)
    return await _vista_previa(ctx, borrador)


async def _vista_previa(ctx: Contexto, borrador: presentaciones.Borrador) -> str | Respuesta:
    """El texto del borrador y, detrás, cómo quedarán sus imágenes. Van en dos mensajes: como pie
    de una imagen, AltAmino no enseña un texto tan largo (visto en vivo el 2026-12-03)."""
    texto = textos.PRESENTACION_PREPARADA.format(titulo=borrador.titulo, contenido=borrador.contenido)
    try:
        imagen = imagenes_blog.maqueta(await fotos.descargar_foto(ctx.foto_bot))
    except Exception as error:
        log.warning("No pude dibujar la maqueta de la presentación: %s", error)
        return texto
    if ctx.enviar_a is None:
        return Respuesta(texto, imagen=imagen, respaldo=texto)
    await ctx.enviar_a(ctx.chat_id, texto)
    return Respuesta(textos.PRESENTACION_PIE_IMAGEN, imagen=imagen, respaldo=textos.PRESENTACION_PIE_IMAGEN)


def _borrador_presentacion(ctx: Contexto) -> presentaciones.Borrador | None:
    try:
        return presentaciones.cargar(ctx.db, ctx.com_id)
    except ValueError as error:
        log.error("No pude leer el borrador de presentación de %s: %s", ctx.com_id, error)
        raise


async def _ver_presentacion(ctx: Contexto) -> str | Respuesta:
    try:
        borrador = _borrador_presentacion(ctx)
    except ValueError:
        return textos.PRESENTACION_BORRADOR_DANADO
    if borrador is None:
        return textos.PRESENTACION_SIN_BORRADOR
    if borrador.estado == "publicando":
        return textos.PRESENTACION_RESULTADO_INCIERTO
    return await _vista_previa(ctx, borrador)


def _cancelar_presentacion(ctx: Contexto) -> str:
    if len(ctx.args) > 2 or (len(ctx.args) == 2 and ctx.args[1].lower() != "confirmar"):
        return textos.PRESENTACION_FORMATO
    try:
        borrador = presentaciones.cargar(ctx.db, ctx.com_id)
    except ValueError as error:
        log.error("No pude leer el borrador de presentación de %s: %s", ctx.com_id, error)
        presentaciones.borrar(ctx.db, ctx.com_id)
        return textos.PRESENTACION_CANCELADA
    if borrador is None:
        return textos.PRESENTACION_SIN_BORRADOR
    if borrador.estado == "publicando" and len(ctx.args) != 2:
        return textos.PRESENTACION_CANCELAR_CONFIRMAR
    presentaciones.borrar(ctx.db, ctx.com_id)
    return textos.PRESENTACION_CANCELADA


async def _publicar_presentacion(ctx: Contexto) -> str:
    if len(ctx.args) != 1:
        return textos.PRESENTACION_FORMATO
    if ctx.sub_client is None:
        return textos.PRESENTACION_SIN_CONEXION
    try:
        borrador = _borrador_presentacion(ctx)
    except ValueError:
        return textos.PRESENTACION_BORRADOR_DANADO
    if borrador is None:
        return textos.PRESENTACION_SIN_BORRADOR
    if borrador.estado == "publicando":
        return textos.PRESENTACION_RESULTADO_INCIERTO
    repetida = await _ya_publicada(ctx, borrador)
    if repetida is not None:
        return textos.PUBLICACION_REPETIDA.format(
            titulo=repetida.titulo, enlace=publicaciones.enlace(ctx.com_id, repetida.blog_id))
    imagenes = await _imagenes_presentacion(ctx)
    if imagenes is None:
        return textos.PRESENTACION_IMAGENES_ERROR

    publicando = presentaciones.Borrador(
        borrador.titulo, borrador.contenido, borrador.origen_id, "publicando")
    presentaciones.guardar(ctx.db, ctx.com_id, publicando)
    try:
        blog_id = await api.publicar_blog_con_imagenes(
            ctx.sub_client, ctx.com_id, publicando.titulo, publicando.contenido, imagenes)
    except Exception as error:
        log.warning("No pude confirmar la publicación de presentación en %s: %s", ctx.com_id, error)
        return textos.PRESENTACION_RESULTADO_INCIERTO
    if not blog_id:
        log.error("AltAmino no devolvió el ID del blog de presentación en %s", ctx.com_id)
        return textos.PRESENTACION_RESULTADO_INCIERTO
    presentaciones.apuntar_publicada(ctx.db, ctx.com_id, blog_id)
    presentaciones.borrar(ctx.db, ctx.com_id)
    return textos.PRESENTACION_PUBLICADA.format(enlace=_enlace_blog(ctx, blog_id))


async def _ya_publicada(ctx: Contexto, borrador: presentaciones.Borrador) -> propias.Publicacion | None:
    """Si Bigotes ya tiene un blog con ese título o ese texto. Si AltAmino no deja mirarlo, se
    publica igual: la presentación ya se publica una sola vez."""
    try:
        mias = await publicaciones.leer(ctx.sub_client, ctx.db, ctx.com_id, ctx.bot_id)
    except Exception as error:
        log.warning("No pude mirar mis publicaciones antes de presentarme en %s: %s", ctx.com_id, error)
        return None
    return propias.repetida(mias, borrador.titulo, borrador.contenido)


async def _imagenes_presentacion(ctx: Contexto) -> list[str] | None:
    """Los enlaces de las imágenes del blog, en el orden de Amino: 1 la foto de Bigotes, 2 y 3
    blancas (así en el feed solo se ve la foto). Se suben antes de marcar nada: si algo falla, no
    se publicó nada y se puede reintentar. None si no se pudieron subir."""
    try:
        #la foto de perfil ya está en AltAmino: se enlaza tal cual; sin ella, el gatito dibujado
        portada = ctx.foto_bot or await api.subir_imagen(
            ctx.sub_client, ctx.com_id, imagenes_blog.jpeg_portada(None))
        blanca = imagenes_blog.jpeg_blanca()
        blancas = [await api.subir_imagen(ctx.sub_client, ctx.com_id, blanca) for _ in range(2)]
    except Exception as error:
        log.warning("No pude subir las imágenes de la presentación en %s: %s", ctx.com_id, error)
        return None
    imagenes = [portada, *blancas]
    if not all(imagenes):
        log.error("AltAmino no devolvió el enlace de una imagen de la presentación en %s", ctx.com_id)
        return None
    return [enlace for enlace in imagenes if enlace]


def _enlace_blog(ctx: Contexto, blog_id: str) -> str:
    return f"[Ver blog|ndc://x{ctx.com_id}/blog/{blog_id}]"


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
                                       [(p[0], p[2], p[3], p[4], p[5]) for p in puestos], ctx.tema.clave)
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
    if not isinstance(chat_id, str):
        return textos.UNETE_NO_ES_CHAT
    if chat_id == ctx.chat_id:
        return textos.UNETE_YA_ESTOY
    fallo, titulo, _ = await entrar_en_chat(ctx.sub_client, ctx.com_id, chat_id, (CHAT_PUBLICO,))
    if fallo:
        return fallo
    if ctx.enviar_a is not None:
        try:
            await ctx.enviar_a(chat_id, textos.SALUDO_UNETE.format(nombre=textos.nombre(ctx.autor_nick)))
        except Exception as error:
            log.debug("No pude enviar el saludo al chat al que me uni: %s", error)
    return textos.UNETE_OK.format(titulo=titulo)


#logros
#seguir: cada uno decide si Bigotes le sigue (seguir a todos solo, con !config seguir si)
@comando("seguir")
async def _seguir(ctx: Contexto) -> str:
    if ctx.sub_client is None:
        return textos.SEGUIR_FALLO
    if ctx.bot_id and ctx.autor_id == ctx.bot_id:
        return textos.SEGUIR_FALLO
    try:
        respuesta = await api.seguir(ctx.sub_client, ctx.com_id, ctx.autor_id)
    except Exception as error:
        log.warning("No pude seguir a %s: %s", ctx.autor_id, error)
        return textos.SEGUIR_FALLO
    if not seguir.fue_bien(respuesta):
        return textos.SEGUIR_FALLO
    seguir.apuntar(ctx.db, ctx.com_id, [ctx.autor_id])
    return textos.SEGUIR_OK.format(nombre=textos.nombre(ctx.autor_nick))


@comando("dejar-de-seguir")
async def _dejar_de_seguir(ctx: Contexto) -> str:
    if ctx.sub_client is None:
        return textos.SEGUIR_FALLO
    try:
        respuesta = await api.dejar_de_seguir(ctx.sub_client, ctx.com_id, ctx.autor_id)
    except Exception as error:
        log.warning("No pude dejar de seguir a %s: %s", ctx.autor_id, error)
        return textos.SEGUIR_FALLO
    if not seguir.fue_bien(respuesta):
        return textos.SEGUIR_FALLO
    #se queda apuntado: así seguir a todos (si está encendido) no vuelve a seguirle
    seguir.apuntar(ctx.db, ctx.com_id, [ctx.autor_id])
    return textos.DEJAR_DE_SEGUIR_OK.format(nombre=textos.nombre(ctx.autor_nick))


@comando("logros", persona=True)
async def _logros(ctx: Contexto) -> str:
    user_id = objetivo_perfil(ctx.menciones, ctx.autor_id)
    if ctx.bot_id and user_id == ctx.bot_id:
        return textos.LOGROS_BIGOTES
    nombre = textos.nombre(ctx.autor_nick if user_id == ctx.autor_id else await nick_de(ctx, user_id))
    tiene = logros.conseguidos(ctx.db, ctx.com_id, user_id)
    return textos.lista_logros(nombre, [(lg.nombre, lg.descripcion, lg.clave in tiene) for lg in logros.catalogo(ctx.tema)])


# ---------- !bienvenida y !despedida (staff) ----------

#lo que se escribe en el comando para cada texto: !bienvenida chat, !bienvenida muro, !despedida texto
_DONDE = {"chat": "chat", "muro": "muro", "texto": "despedida"}
_NOMBRES = {"chat": "La bienvenida del chat", "muro": "La bienvenida del muro", "despedida": "La despedida"}


def _fallo(fallo: str, tipo: str) -> str:
    if fallo.startswith("{"):
        validas = bienvenidas.VARIABLES_DESPEDIDA if tipo == "despedida" else tuple(bienvenidas.VARIABLES)
        return textos.TEXTO_VARIABLE_MALA.format(variable=fallo, validas=", ".join(validas))
    ejemplo = textos.EJEMPLOS_DESPEDIDA[0] if tipo == "despedida" else textos.EJEMPLOS_BIENVENIDA[0]
    return textos.TEXTO_FALLOS[fallo].format(ejemplo=ejemplo, maximo=bienvenidas.MAX_LARGO,
                                            lineas=bienvenidas.MAX_LINEAS)


async def _prueba(ctx: Contexto, tipo: str) -> str:
    """El texto tal cual saldría, con quien lo pide de ejemplo."""
    if tipo == "despedida":
        texto = bienvenidas.despedida(ctx.db, ctx.com_id, ctx.autor_nick)
    else:
        texto = await bienvenidas.mensaje(ctx.db, ctx.ajustes, ctx.sub_client, ctx.com_id, ctx.autor_nick,
                                          en_muro=tipo == "muro")
    return textos.PRUEBA + "\n" + texto


async def _textos_propios(ctx: Contexto, tipos: tuple[str, ...], palabra: str, ejemplos: list[str]):
    """Lo común de !bienvenida y !despedida: enseñar, cambiar, probar y restaurar."""
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion == "probar":
        tipo = tipos[1] if len(tipos) > 1 and len(ctx.args) > 1 and ctx.args[1].lower() == "muro" else tipos[0]
        return await _prueba(ctx, tipo)
    if opcion == "restaurar":
        elegido = ctx.args[1].lower() if len(ctx.args) > 1 else ""
        quitar = [_DONDE[elegido]] if _DONDE.get(elegido) in tipos else list(tipos)
        for tipo in quitar:
            bienvenidas.poner(ctx.db, ctx.com_id, tipo, None)
        return textos.TEXTO_RESTAURADO.format(que=" y ".join(_NOMBRES[t].lower() for t in quitar).capitalize())
    if _DONDE.get(opcion) in tipos:
        tipo = _DONDE[opcion]
        fallo = bienvenidas.poner(ctx.db, ctx.com_id, tipo, tras_palabras(ctx.texto, 1))
        if fallo is not None:
            return _fallo(fallo, tipo)
        probar = f"{textos.PREFIJO}{palabra} probar" + (" muro" if tipo == "muro" else "")
        return textos.TEXTO_OK.format(que=_NOMBRES[tipo], probar=probar)
    ajustes = ctx.ajustes
    encendidos = {"chat": "bienvenida-chat", "muro": "bienvenida-muro", "despedida": "despedida"}
    filas = [(t if t != "despedida" else "en el chat",
              bienvenidas.personalizado(ctx.db, ctx.com_id, t) is not None,
              ajustes is not None and ajustes.si(encendidos[t])) for t in tipos]
    variables = ({v: bienvenidas.VARIABLES[v] for v in bienvenidas.VARIABLES_DESPEDIDA}
                 if tipos == ("despedida",) else bienvenidas.VARIABLES)
    titulo = "La despedida" if tipos == ("despedida",) else "La bienvenida"
    return textos.textos_propios(titulo, filas, variables, ejemplos)


@comando("bienvenida", solo_staff=True)
async def _bienvenida(ctx: Contexto):
    """!bienvenida: cómo está. !bienvenida chat texto o !bienvenida muro texto: cambiarla.
    !bienvenida probar [muro] y !bienvenida restaurar [chat|muro]."""
    return await _textos_propios(ctx, ("chat", "muro"), "bienvenida", textos.EJEMPLOS_BIENVENIDA)


@comando("despedida", solo_staff=True)
async def _despedida(ctx: Contexto):
    """!despedida: cómo está. !despedida texto ..., !despedida probar y !despedida restaurar."""
    return await _textos_propios(ctx, ("despedida",), "despedida", textos.EJEMPLOS_DESPEDIDA)
