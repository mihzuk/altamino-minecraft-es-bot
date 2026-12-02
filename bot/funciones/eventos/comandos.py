"""Encuestas, sorteos y recordatorios."""

import time

from bot import textos
from bot.comandos.base import (
    Contexto,
    Respuesta,
    comando,
    tarjeta_ranking,
)
from bot.funciones.eventos import agenda, curiosidades, resumen, retos
from bot.funciones.eventos.encuestas import DURACION as DURACION_ENCUESTA
from bot.funciones.eventos.encuestas import separar_encuesta
from bot.funciones.eventos.sorteos import leer_sorteo, resolver
from bot.nucleo import tiempo
from bot.nucleo.tiempo import escribir_duracion, leer_duracion


@comando("encuesta")
def _encuesta(ctx: Contexto) -> str | None:
    separada = separar_encuesta(" ".join(ctx.args))
    if separada is None:
        return textos.ENCUESTA_FORMATO
    pregunta, opciones = separada
    if ctx.encuestas is None:
        return None
    encuesta = ctx.encuestas.crear(ctx.chat_id, pregunta, opciones, ctx.autor_id)
    if encuesta is None:
        return textos.ENCUESTA_EN_MARCHA
    return textos.encuesta(textos.nombre(ctx.autor_nick), pregunta, opciones, DURACION_ENCUESTA // 60)


@comando("votar")
def _votar(ctx: Contexto) -> str:
    if ctx.encuestas is None:
        return textos.ENCUESTA_NINGUNA
    encuesta = ctx.encuestas.activa(ctx.chat_id)
    if encuesta is None:
        return textos.ENCUESTA_NINGUNA
    opcion = ctx.encuestas.votar(ctx.chat_id, ctx.autor_id, " ".join(ctx.args))
    if opcion is None:
        return textos.VOTO_NO_VALIDO.format(maximo=len(encuesta.opciones))
    return textos.VOTO_APUNTADO.format(opcion=encuesta.opciones[opcion])


@comando("resultados")
def _resultados(ctx: Contexto) -> str:
    if ctx.encuestas is None:
        return textos.ENCUESTA_NINGUNA
    encuesta = ctx.encuestas.activa(ctx.chat_id)
    if encuesta is None:
        return textos.ENCUESTA_NINGUNA
    return textos.resultados(encuesta.pregunta, encuesta.opciones, encuesta.recuento(), final=False)


@comando("cerrar", mira_staff=True)
def _cerrar(ctx: Contexto) -> str:
    if ctx.encuestas is None:
        return textos.ENCUESTA_NINGUNA
    encuesta = ctx.encuestas.activa(ctx.chat_id)
    if encuesta is None:
        return textos.ENCUESTA_NINGUNA
    #solo quien la creó o el staff
    if ctx.autor_id != encuesta.autor_id and not ctx.es_staff:
        return textos.CERRAR_SIN_PERMISO
    ctx.encuestas.cerrar(ctx.chat_id, encuesta)
    return textos.resultados(encuesta.pregunta, encuesta.opciones, encuesta.recuento(), final=True)


@comando("sorteo", mira_staff=True)
def _sorteo(ctx: Contexto) -> str:
    abierto = ctx.db.sorteo_abierto(ctx.com_id, ctx.chat_id)
    #sin nada más: cómo va el sorteo de este chat
    if not ctx.args:
        if abierto is None:
            return textos.SORTEO_FORMATO if ctx.es_staff else textos.SORTEO_NINGUNO
        return textos.sorteo_estado(
            abierto.premio, len(ctx.db.participantes(abierto.id)), abierto.ganadores,
            escribir_duracion(abierto.termina - time.time()))
    #abrir uno nuevo es cosa del staff
    if not ctx.es_staff:
        return textos.SOLO_STAFF
    if abierto is not None:
        return textos.SORTEO_EN_MARCHA
    pedido = leer_sorteo(ctx.args)
    if pedido is None:
        return textos.SORTEO_FORMATO
    ctx.db.crear_sorteo(ctx.com_id, ctx.chat_id, pedido.premio, ctx.autor_id, pedido.ganadores,
                        int(time.time() + pedido.segundos))
    return textos.sorteo_anuncio(pedido.premio, pedido.ganadores, escribir_duracion(pedido.segundos))


@comando("participar")
def _participar(ctx: Contexto) -> str:
    abierto = ctx.db.sorteo_abierto(ctx.com_id, ctx.chat_id)
    if abierto is None:
        return textos.SORTEO_NINGUNO
    nuevo = ctx.db.participar(abierto.id, ctx.autor_id, ctx.autor_nick)
    total = len(ctx.db.participantes(abierto.id))
    plantilla = textos.PARTICIPAR_OK if nuevo else textos.PARTICIPAR_YA
    return plantilla.format(total=total)


def resultado_sorteo(sorteo, resultado) -> Respuesta:
    """El anuncio de los ganadores, mencionándolos."""
    ganadores, total = resultado
    nombres = [textos.nombre(nick) for _, nick in ganadores]
    return Respuesta(
        textos.sorteo_resultado(sorteo.premio, nombres, total),
        menciones=[user_id for user_id, _ in ganadores],
    )


@comando("sortear", solo_staff=True)
def _sortear(ctx: Contexto):
    abierto = ctx.db.sorteo_abierto(ctx.com_id, ctx.chat_id)
    if abierto is None:
        return textos.SORTEO_NINGUNO
    resultado = resolver(ctx.db, abierto)
    if resultado is None:
        return textos.SORTEO_NINGUNO
    return resultado_sorteo(abierto, resultado)


#recordatorios
MAX_RECORDATORIOS = 5
MAX_LARGO_RECORDATORIO = 150


@comando("recordar")
def _recordar(ctx: Contexto) -> str:
    segundos = leer_duracion(ctx.args[0]) if ctx.args else None
    texto = " ".join(ctx.args[1:]).strip()
    if segundos is None or not texto or len(texto) > MAX_LARGO_RECORDATORIO:
        return textos.RECORDAR_FORMATO
    if len(ctx.db.recordatorios_pendientes(ctx.com_id, ctx.autor_id)) >= MAX_RECORDATORIOS:
        return textos.RECORDAR_LIMITE.format(maximo=MAX_RECORDATORIOS)
    ctx.db.crear_recordatorio(ctx.com_id, ctx.chat_id, ctx.autor_id, ctx.autor_nick, texto,
                              int(time.time() + segundos))
    return textos.RECORDAR_OK.format(cuando=escribir_duracion(segundos))


@comando("recordatorios")
def _recordatorios(ctx: Contexto) -> str:
    pendientes = ctx.db.recordatorios_pendientes(ctx.com_id, ctx.autor_id)
    if not pendientes:
        return textos.RECORDATORIOS_VACIO
    ahora = time.time()
    filas = [(r.texto, "en " + escribir_duracion(r.cuando - ahora)) for r in pendientes]
    return textos.recordatorios(filas)


@comando("olvidar")
def _olvidar(ctx: Contexto) -> str:
    pendientes = ctx.db.recordatorios_pendientes(ctx.com_id, ctx.autor_id)
    #!olvidar 2 quita el segundo de la lista de !recordatorios
    if not ctx.args or not ctx.args[0].isdigit() or not 1 <= int(ctx.args[0]) <= len(pendientes):
        return textos.OLVIDAR_NO
    elegido = pendientes[int(ctx.args[0]) - 1]
    ctx.db.borrar_recordatorio(elegido.id, ctx.autor_id)
    return textos.OLVIDAR_OK.format(texto=elegido.texto)


def aviso_recordatorio(recordatorio) -> Respuesta:
    """El mensaje que se manda cuando toca, mencionando a quien lo pidió."""
    return Respuesta(
        textos.recordatorio(textos.nombre(recordatorio.nickname), recordatorio.texto),
        menciones=[recordatorio.user_id],
    )


#eventos de la comunidad
def _evento_elegido(ctx: Contexto) -> agenda.Evento | None:
    """!voy 3 elige el evento 3; !voy solo, el próximo de este chat (o el único de la comunidad)."""
    if ctx.args and ctx.args[0].isdigit():
        evento = agenda.obtener(ctx.db, ctx.com_id, int(ctx.args[0]))
        return evento if evento and not evento.cancelado and evento.cuando > ctx.db.ahora() else None
    proximos = agenda.proximos(ctx.db, ctx.com_id)
    del_chat = [e for e in proximos if e.chat_id == ctx.chat_id]
    if del_chat:
        return del_chat[0]
    return proximos[0] if len(proximos) == 1 else None


@comando("evento", solo_staff=True)
def _evento(ctx: Contexto):
    #!evento borrar 3
    if ctx.args and ctx.args[0].lower() in ("borrar", "cancelar"):
        if len(ctx.args) < 2 or not ctx.args[1].isdigit():
            return textos.EVENTO_FORMATO
        evento = agenda.cancelar(ctx.db, ctx.com_id, int(ctx.args[1]))
        if evento is None:
            return textos.EVENTO_NO_EXISTE
        apuntados = agenda.asistentes(ctx.db, evento.id)[:agenda.MAX_MENCIONES]
        return Respuesta(textos.evento_cancelado(evento.titulo, [textos.nombre(n) for _, n in apuntados]),
                         menciones=[u for u, _ in apuntados])
    #!evento 5/12 18:00 Torneo de construcción
    if len(ctx.args) < 3:
        return textos.EVENTO_FORMATO
    cuando = agenda.leer_cuando(ctx.args[0], ctx.args[1])
    titulo = " ".join(ctx.args[2:]).strip()
    if cuando is None or not titulo or len(titulo) > agenda.MAX_TITULO:
        return textos.EVENTO_FORMATO
    if len(agenda.proximos(ctx.db, ctx.com_id)) >= agenda.MAX_EVENTOS:
        return textos.EVENTO_LLENO.format(maximo=agenda.MAX_EVENTOS)
    evento = agenda.crear(ctx.db, ctx.com_id, ctx.chat_id, titulo, int(cuando.timestamp()), ctx.autor_id)
    return textos.evento_creado(evento.id, evento.titulo, tiempo.fecha_larga(evento.cuando))


@comando("eventos")
def _eventos(ctx: Contexto) -> str:
    proximos = agenda.proximos(ctx.db, ctx.com_id)
    if not proximos:
        return textos.EVENTOS_VACIO
    return textos.lista_eventos([(e.id, e.titulo, tiempo.fecha_larga(e.cuando), len(agenda.asistentes(ctx.db, e.id)))
                                 for e in proximos])


@comando("voy")
def _voy(ctx: Contexto) -> str:
    evento = _evento_elegido(ctx)
    if evento is None:
        return textos.VOY_CUAL
    if not agenda.apuntar(ctx.db, evento.id, ctx.autor_id, ctx.autor_nick):
        return textos.VOY_YA.format(titulo=evento.titulo)
    return textos.VOY_OK.format(titulo=evento.titulo, cuando=tiempo.fecha_larga(evento.cuando),
                                total=len(agenda.asistentes(ctx.db, evento.id)))


@comando("novoy")
def _novoy(ctx: Contexto) -> str:
    evento = _evento_elegido(ctx)
    if evento is None:
        return textos.VOY_CUAL
    if not agenda.desapuntar(ctx.db, evento.id, ctx.autor_id):
        return textos.NOVOY_NO.format(titulo=evento.titulo)
    return textos.NOVOY_OK.format(titulo=evento.titulo)


def aviso_evento(db, evento: agenda.Evento, nivel: int) -> Respuesta:
    """El aviso del día antes, de la hora antes o de empezar, mencionando a los apuntados."""
    apuntados = agenda.asistentes(db, evento.id)[:agenda.MAX_MENCIONES]
    return Respuesta(textos.aviso_evento(nivel, evento.id, evento.titulo, tiempo.fecha_larga(evento.cuando),
                                         [textos.nombre(n) for _, n in apuntados]),
                     menciones=[u for u, _ in apuntados])


#resumen semanal
async def mensaje_resumen(db, com_id, sub_client, foto_bot: str | None, con_tarjeta: bool,
                          tema: str = "minecraft"):
    """El resumen de la semana: texto, y la tarjeta de los más activos si se puede."""
    datos_semana = resumen.de_la_semana(db, com_id)
    if datos_semana.vacio:
        return textos.RESUMEN_VACIO
    texto = textos.resumen_semanal(
        [(textos.nombre(n), m) for _, n, m in datos_semana.activos], datos_semana.mensajes, datos_semana.nuevos,
        [(textos.nombre(n), cuando) for n, cuando in datos_semana.cumples],
        [(textos.nombre(n), e) for n, e in datos_semana.ricos])
    if not con_tarjeta or not datos_semana.activos:
        return texto
    try:
        imagen = await tarjeta_ranking(sub_client, foto_bot, textos.TITULO_RESUMEN, textos.SUBTITULO_RESUMEN,
                                       [(n, str(m), "mensajes", None, u) for u, n, m in datos_semana.activos], tema)
    except Exception:
        return texto
    return Respuesta(texto, imagen=imagen, respaldo=texto)


@comando("resumen", mira_staff=True)
async def _resumen(ctx: Contexto):
    """!resumen: el de esta semana hasta ahora. !resumen aquí / !resumen no (staff): dónde se publica
    cada domingo."""
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion in ("aqui", "aquí", "no"):
        if not ctx.es_staff:
            return textos.SOLO_STAFF
        resumen.poner_chat(ctx.db, ctx.com_id, ctx.chat_id if opcion != "no" else None)
        return textos.RESUMEN_AQUI if opcion != "no" else textos.RESUMEN_QUITADO
    return await mensaje_resumen(ctx.db, ctx.com_id, ctx.sub_client, ctx.foto_bot, ctx.tarjetas, ctx.tema.clave)


#reto semanal de construcción
def _staff_aqui(ctx: Contexto, poner, aqui: str, quitado: str) -> str:
    """!x aquí / !x no (staff): en qué chat se publica algo."""
    if not ctx.es_staff:
        return textos.SOLO_STAFF
    quitar = ctx.args[0].lower() == "no"
    poner(ctx.db, ctx.com_id, None if quitar else ctx.chat_id)
    return quitado if quitar else aqui


@comando("desafio", mira_staff=True, requiere="retos")
def _desafio(ctx: Contexto) -> str:
    """!desafio: el de esta semana. Staff: !desafio aquí / !desafio no, y !desafio tema texto."""
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion in ("aqui", "aquí", "no"):
        respuesta = _staff_aqui(ctx, retos.poner_chat, textos.RETO_AQUI, textos.RETO_QUITADO)
        #al elegir el chat, el reto de esta semana empieza ya
        if opcion != "no" and ctx.es_staff and retos.actual(ctx.db, ctx.com_id) is None:
            nuevo = retos.empezar(ctx.db, ctx.com_id, ctx.chat_id, carpeta=ctx.tema.carpeta)
            return respuesta + "\n\n" + textos.reto_nuevo(nuevo.tema, retos.PREMIO_GANADOR)
        return respuesta
    if opcion == "tema" and len(ctx.args) > 1:
        if not ctx.es_staff:
            return textos.SOLO_STAFF
        chat = retos.chat(ctx.db, ctx.com_id)
        if chat is None:
            return textos.RETO_SIN_CHAT
        tema = " ".join(ctx.args[1:])[:100]
        actual = retos.actual(ctx.db, ctx.com_id)
        retos.empezar(ctx.db, ctx.com_id, actual.chat_id if actual else chat, tema=tema)
        return textos.RETO_TEMA_OK.format(tema=tema)
    if retos.chat(ctx.db, ctx.com_id) is None:
        return textos.RETO_SIN_CHAT
    actual = retos.actual(ctx.db, ctx.com_id)
    if actual is None:
        return textos.RETO_ESPERA
    return textos.reto_semanal(actual.tema, retos.fase(), retos.falta(), len(retos.entregas(ctx.db, ctx.com_id)),
                       retos.PREMIO_GANADOR)


def _reto_activo(ctx: Contexto) -> tuple[retos.Reto | None, str | None]:
    """El reto en marcha, o el aviso de por qué no hay."""
    if retos.chat(ctx.db, ctx.com_id) is None:
        return None, textos.RETO_SIN_CHAT
    actual = retos.actual(ctx.db, ctx.com_id)
    if actual is None:
        return None, textos.RETO_ESPERA
    return actual, None


@comando("entregar", requiere="retos")
def _entregar(ctx: Contexto) -> str:
    actual, aviso = _reto_activo(ctx)
    if aviso:
        return aviso
    if retos.fase() != "entregas":
        return textos.RETO_ENTREGAS_CERRADAS
    enlace = ctx.args[0] if ctx.args else ""
    if not enlace.startswith(("http://", "https://")) or len(enlace) > 300:
        return textos.RETO_ENTREGAR_FORMATO
    nombre = textos.nombre(ctx.autor_nick)
    if not retos.entregar(ctx.db, ctx.com_id, ctx.autor_id, ctx.autor_nick, enlace):
        return textos.RETO_ENTREGA_CAMBIADA.format(nombre=nombre)
    numero = next(e.numero for e in retos.entregas(ctx.db, ctx.com_id) if e.user_id == ctx.autor_id)
    return textos.RETO_ENTREGA_NUEVA.format(nombre=nombre, numero=numero)


@comando("entregas", requiere="retos")
def _entregas(ctx: Contexto) -> str:
    actual, aviso = _reto_activo(ctx)
    if aviso:
        return aviso
    lista = retos.entregas(ctx.db, ctx.com_id)
    if not lista:
        return textos.RETO_SIN_ENTREGAS
    #sin aviso, hay reto
    assert actual is not None
    #los votos solo se ven cuando ya se vota, para no influir antes
    return textos.entregas_reto(actual.tema, [(e.numero, textos.nombre(e.nickname), e.enlace, e.votos) for e in lista],
                                con_votos=retos.fase() == "votacion")


@comando("votarreto", requiere="retos")
def _votar_reto(ctx: Contexto) -> str:
    actual, aviso = _reto_activo(ctx)
    if aviso:
        return aviso
    if retos.fase() != "votacion":
        return textos.RETO_VOTO_ANTES
    if not ctx.args or not ctx.args[0].isdigit():
        return textos.RETO_VOTAR_FORMATO
    votada = retos.votar(ctx.db, ctx.com_id, ctx.autor_id, int(ctx.args[0]))
    if votada == "no-existe":
        return textos.RETO_VOTO_NO_EXISTE
    if votada == "propia":
        return textos.RETO_VOTO_PROPIO
    #los dos textos de error ya se han mirado: es la entrega votada
    assert not isinstance(votada, str)
    return textos.RETO_VOTO_OK.format(nombre=textos.nombre(votada.nickname))


def anuncio_reto(resultado: retos.Resultado) -> Respuesta:
    """El final de un reto, mencionando a quien gana."""
    ganadores = [(textos.mencion(e.nickname or "aventurero"), e.votos) for e in resultado.ganadores]
    texto = textos.resultado_reto(resultado.reto.tema, ganadores, len(resultado.entregas), retos.PREMIO_GANADOR,
                                  retos.PREMIO_PARTICIPAR)
    return Respuesta(texto, menciones=[e.user_id for e in resultado.ganadores])


#el dato curioso
@comando("dato", mira_staff=True)
def _dato(ctx: Contexto) -> str:
    """!dato: uno al azar. !dato aquí / !dato no (staff): dónde se publica el del día."""
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion in ("aqui", "aquí", "no"):
        return _staff_aqui(ctx, curiosidades.poner_chat, textos.DATO_AQUI, textos.DATO_QUITADO)
    return textos.dato(curiosidades.al_azar(carpeta=ctx.tema.carpeta))
