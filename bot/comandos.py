"""Lógica de los comandos. No depende de la conexión, así que se puede probar sola."""

import asyncio
import random
import time
from dataclasses import dataclass, field
from datetime import date

from bot import cumpleanos, ranking, textos
from bot.borrados import RegistroBorrados, historial
from bot.db import BaseDeDatos
from bot.encuestas import DURACION as DURACION_ENCUESTA
from bot.encuestas import GestorEncuestas, separar_encuesta
from bot.fotos import descargar_varias
from bot.sorteos import leer_sorteo, resolver
from bot.tarjetas import DatosPerfil, FilaTop, tarjeta_perfil, tarjeta_top
from bot.tiempo import escribir_duracion, leer_duracion
from bot.trivia import LETRAS, TIEMPO, GestorTrivia


@dataclass
class Contexto:
    """Todo lo que un comando necesita saber del mensaje que lo pidió."""

    args: list[str]
    autor_id: str
    autor_nick: str | None
    com_id: str
    db: BaseDeDatos
    es_staff: bool = False
    menciones: list[str] = field(default_factory=list)
    #el ID del propio bot, para saber cuándo le mencionan a él
    bot_id: str | None = None
    #datos del bot para !estado
    encendido_desde: float = 0.0
    comandos_respondidos: int = 0
    #perfil de AltAmino (nivel, reputación) de la persona que se consulta, si el comando lo pide
    perfil_nativo: object | None = None
    #el chat donde se escribió el comando
    chat_id: str = ""
    #mensajes borrados recientes (solo en memoria) y partidas de trivia
    borrados: RegistroBorrados | None = None
    trivia: GestorTrivia | None = None
    encuestas: GestorEncuestas | None = None
    #para los comandos que necesitan preguntar algo a AltAmino (como !top)
    sub_client: object | None = None
    #si es True, !perfil y !top responden con una tarjeta como imagen
    tarjetas: bool = False
    #enlace de la foto de perfil de Bigotes en AltAmino, para firmar las tarjetas
    foto_bot: str | None = None


@dataclass(frozen=True)
class Comando:
    accion: object
    solo_staff: bool = False
    #si es True, antes de responder se consulta en AltAmino el perfil de quien se mira
    perfil_nativo: bool = False
    #si es True, se comprueba bien si quien escribe es staff aunque el comando no sea solo
    #para el staff (por ejemplo !cerrar: lo puede usar quien creó la encuesta o el staff)
    mira_staff: bool = False


COMANDOS: dict[str, Comando] = {}


def comando(nombre: str, solo_staff: bool = False, perfil_nativo: bool = False,
            mira_staff: bool = False):
    """Registra una función como comando: @comando("dado")."""

    def registrar(funcion):
        COMANDOS[nombre] = Comando(funcion, solo_staff, perfil_nativo, mira_staff)
        return funcion

    return registrar


def separar(texto: str | None) -> tuple[str, list[str]] | None:
    """Separa "!perfil @Alex" en ("perfil", ["@Alex"]). None si no es un comando."""
    if not texto or not texto.startswith(textos.PREFIJO):
        return None
    partes = texto[len(textos.PREFIJO):].split()
    if not partes:
        return None
    return partes[0].lower(), partes[1:]


def responder(texto: str | None, ctx: Contexto) -> str | None:
    """Devuelve la respuesta a un comando, o None si el mensaje no es un comando conocido.

    Compara la palabra completa, así "!r" no se confunde con "!reglas".
    Los comandos que preguntan a AltAmino son async: con ellos devuelve algo que hay que esperar.
    """
    separado = separar(texto)
    if separado is None:
        return None
    nombre, args = separado
    cmd = COMANDOS.get(nombre)
    if cmd is None:
        return None
    if cmd.solo_staff and not ctx.es_staff:
        return textos.SOLO_STAFF
    ctx.args = args
    return cmd.accion(ctx)


def _fecha(segundos: int) -> str:
    return time.strftime("%d/%m/%Y", time.localtime(segundos))


_duracion = escribir_duracion


@dataclass(frozen=True)
class Respuesta:
    """Una respuesta con algo más que texto: menciones (les llega la notificación) o una imagen."""

    texto: str
    menciones: list[str] = field(default_factory=list)
    #una tarjeta en JPEG que va en el mismo mensaje que el texto
    imagen: bytes | None = None
    #el texto completo por si la imagen no se puede enviar
    respaldo: str | None = None


@comando("ayuda")
def _ayuda(ctx: Contexto) -> str:
    if ctx.args:
        nombre = ctx.args[0].lower().lstrip(textos.PREFIJO)
        #!ayuda juegos: igual que !ayuda-juegos
        if nombre in textos.AYUDA_SECCIONES:
            return textos.AYUDA_SECCIONES[nombre]
        if nombre == "staff" and ctx.es_staff:
            return textos.AYUDA_STAFF
        #!ayuda trivia: solo la de ese comando (con o sin el !)
        buscado = textos.PREFIJO + nombre
        secciones = [filas for _, _, filas in textos.SECCIONES_AYUDA.values()]
        if ctx.es_staff:
            secciones.append(textos.SECCION_STAFF[2])
        for filas in secciones:
            for fila in filas:
                if fila[0] == buscado:
                    return textos.ayuda_comando(fila, textos.DETALLES_AYUDA.get(nombre))
        #comandos que no salen en el menú pero tienen explicación (!ayuda top-dia)
        if nombre in textos.DETALLES_AYUDA and (nombre not in COMANDOS or not COMANDOS[nombre].solo_staff
                                               or ctx.es_staff):
            return textos.ayuda_comando((buscado, ""), textos.DETALLES_AYUDA[nombre])
    return textos.AYUDA_CON_STAFF if ctx.es_staff else textos.AYUDA


def _registrar_ayuda(clave: str) -> None:
    """!ayuda-comunidad, !ayuda-juegos, !ayuda-eventos: cada sección con su comando."""

    def accion(ctx: Contexto) -> str:
        return textos.AYUDA_SECCIONES[clave]

    comando(f"ayuda-{clave}")(accion)


for _clave in textos.SECCIONES_AYUDA:
    _registrar_ayuda(_clave)


@comando("ayuda-staff", solo_staff=True)
def _ayuda_staff(ctx: Contexto) -> str:
    return textos.AYUDA_STAFF


@comando("reglas")
def _reglas(ctx: Contexto) -> str:
    return textos.REGLAS


@comando("consejo")
def _consejo(ctx: Contexto) -> str:
    return textos.TITULO_CONSEJO + "\n" + random.choice(textos.CONSEJOS)


@comando("dado")
def _dado(ctx: Contexto) -> str:
    return textos.DADO.format(numero=random.randint(1, 6))


@comando("creeper")
def _creeper(ctx: Contexto) -> str:
    return textos.CREEPER


def objetivo_perfil(menciones: list[str], autor_id: str) -> str:
    """Con mención se mira el perfil de otro; sin mención, el tuyo."""
    return menciones[0] if menciones else autor_id


def _miles(numero: int) -> str:
    #4380 -> 4.380, como se escribe en español
    return f"{numero:,}".replace(",", ".")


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
    texto = _perfil_texto(usuario, nativo)
    #!perfil texto: la versión escrita aunque las tarjetas estén activadas
    if not ctx.tarjetas or "texto" in (a.lower() for a in ctx.args):
        return texto

    nombre = textos.nombre((usuario and usuario.nickname) or getattr(nativo, "nickname", None))
    datos = []
    reputacion = getattr(nativo, "reputation", None)
    if reputacion is not None:
        datos.append(("reputación", _miles(round(float(reputacion)))))
    if usuario is not None:
        datos.append(("mensajes", _miles(usuario.mensajes)))
        datos.append(("trivia", _miles(usuario.aciertos_trivia)))
        if usuario.gracias:
            datos.append(("gracias", _miles(usuario.gracias)))
    subtitulo = (textos.TARJETA_DESDE.format(desde=_fecha(usuario.primera_vez)) if usuario
                 else textos.TARJETA_SIN_MENSAJES)
    try:
        foto, logo, fondo = await descargar_varias(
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


def _perfil_texto(usuario, nativo) -> str:
    """La ficha escrita, como antes de las tarjetas."""
    filas = []
    #nivel y reputación de AltAmino, si se pudieron consultar
    if nativo is not None and getattr(nativo, "level", None) is not None:
        filas.append((textos.ETIQUETA_NIVEL, str(nativo.level)))
    if nativo is not None and getattr(nativo, "reputation", None) is not None:
        filas.append((textos.ETIQUETA_REPUTACION, _miles(round(float(nativo.reputation)))))
    #lo que ha visto Bigotes
    if usuario is not None:
        filas.append((textos.ETIQUETA_MENSAJES, str(usuario.mensajes)))
        filas.append((textos.ETIQUETA_DESDE, "el " + _fecha(usuario.primera_vez)))
        if usuario.aciertos_trivia:
            filas.append((textos.ETIQUETA_TRIVIA, str(usuario.aciertos_trivia)))
        if usuario.gracias:
            filas.append((textos.ETIQUETA_GRACIAS, str(usuario.gracias)))

    nombre = (usuario and usuario.nickname) or getattr(nativo, "nickname", None)
    return textos.perfil(textos.nombre(nombre), filas)


@comando("estado", solo_staff=True)
def _estado(ctx: Contexto) -> str:
    return textos.ESTADO.format(
        tiempo=_duracion(time.time() - ctx.encendido_desde),
        comandos=ctx.comandos_respondidos,
        usuarios=ctx.db.contar_usuarios(ctx.com_id),
    )


@comando("trivia")
def _trivia(ctx: Contexto) -> str:
    partida = ctx.trivia.empezar(ctx.chat_id)
    if partida is None:
        return textos.TRIVIA_EN_MARCHA
    opciones = [(LETRAS[i].upper(), texto) for i, texto in enumerate(partida.opciones)]
    return textos.trivia_pregunta(partida.pregunta, opciones, TIEMPO)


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
            mensajes = await historial(ctx.sub_client, ctx.com_id, ctx.chat_id)
            ctx.borrados.revisar_historial(ctx.chat_id, mensajes)
        except Exception:
            #si falla, enseño los que ya tuviera
            pass
    borrados = ctx.borrados.ultimos(ctx.chat_id, cantidad)
    if not borrados:
        return textos.BORRADOS_VACIO
    filas = []
    for b in borrados:
        hora = time.strftime("%H:%M", time.localtime(b.hora))
        marca = textos.MARCA_MODERACION if b.por_moderacion else ""
        filas.append((f"{hora} {b.autor}{marca}", b.texto))
    return textos.borrados(len(filas), filas)


def _valor(numero: float) -> str:
    return _miles(round(numero))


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
                texto = textos.TOP_FILA_NATIVA.format(valor=_valor(p.valor), nivel=p.nivel or "?")
                numero, unidad = _valor(p.valor), "rep"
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
        }.get(tipo, ("mensajes", textos.TOP_FILA_MENSAJES, "mensajes"))
        for u in ctx.db.mejores(ctx.com_id, columna, ranking.PUESTOS):
            valor = _valor(getattr(u, columna))
            puestos.append((u.nickname, plantilla.format(valor=valor), valor, unidad, None, u.user_id))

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
        *fotos, logo = await descargar_varias([*enlaces, ctx.foto_bot])
        filas = [FilaTop(textos.nombre(p[0]), p[2], p[3], foto)
                 for p, foto in zip(puestos, fotos, strict=True)]
        subtitulo = textos.TOP_SUBTITULOS[tipo]
        imagen = await asyncio.to_thread(tarjeta_top, textos.TITULO_TOP,
                                         subtitulo[:1].upper() + subtitulo[1:], filas, logo)
    except Exception:
        return texto
    return Respuesta(textos.PIE_TOP.format(subtitulo=textos.TOP_SUBTITULOS[tipo]), imagen=imagen,
                     respaldo=texto)


@comando("encuesta")
def _encuesta(ctx: Contexto) -> str:
    separada = separar_encuesta(" ".join(ctx.args))
    if separada is None:
        return textos.ENCUESTA_FORMATO
    pregunta, opciones = separada
    encuesta = ctx.encuestas.crear(ctx.chat_id, pregunta, opciones, ctx.autor_id)
    if encuesta is None:
        return textos.ENCUESTA_EN_MARCHA
    return textos.encuesta(textos.nombre(ctx.autor_nick), pregunta, opciones, DURACION_ENCUESTA // 60)


@comando("votar")
def _votar(ctx: Contexto) -> str:
    encuesta = ctx.encuestas.activa(ctx.chat_id) if ctx.encuestas else None
    if encuesta is None:
        return textos.ENCUESTA_NINGUNA
    opcion = ctx.encuestas.votar(ctx.chat_id, ctx.autor_id, " ".join(ctx.args))
    if opcion is None:
        return textos.VOTO_NO_VALIDO.format(maximo=len(encuesta.opciones))
    return textos.VOTO_APUNTADO.format(opcion=encuesta.opciones[opcion])


@comando("resultados")
def _resultados(ctx: Contexto) -> str:
    encuesta = ctx.encuestas.activa(ctx.chat_id) if ctx.encuestas else None
    if encuesta is None:
        return textos.ENCUESTA_NINGUNA
    return textos.resultados(encuesta.pregunta, encuesta.opciones, encuesta.recuento(), final=False)


@comando("cerrar", mira_staff=True)
def _cerrar(ctx: Contexto) -> str:
    encuesta = ctx.encuestas.activa(ctx.chat_id) if ctx.encuestas else None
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
    hoy = date.today().isoformat()
    dadas = ctx.db.gracias_dadas_hoy(ctx.com_id, ctx.autor_id, hoy)
    if para in dadas:
        return textos.GRACIAS_REPETIDAS
    if len(dadas) >= MAX_GRACIAS_AL_DIA:
        return textos.GRACIAS_LIMITE.format(maximo=MAX_GRACIAS_AL_DIA)
    #el nombre de quien las recibe: el que conozco, o se lo pregunto a AltAmino
    conocido = ctx.db.usuario(ctx.com_id, para)
    nick = conocido.nickname if conocido else None
    if nick is None and ctx.sub_client is not None:
        try:
            nick = getattr(await ctx.sub_client.get_user_info(para), "nickname", None)
        except Exception:
            nick = None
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
    hoy = date.today()
    cerca = cumpleanos.proximos(ctx.db.cumples(ctx.com_id), hoy)
    if not cerca:
        return textos.CUMPLES_VACIO
    return textos.cumples([(textos.nombre(c.nickname), cumpleanos.cuando(faltan, hoy))
                           for c, faltan in cerca])


def felicitacion(cumple) -> Respuesta:
    """El mensaje del día del cumpleaños, mencionando a quien cumple."""
    return Respuesta(textos.felicitacion(textos.nombre(cumple.nickname)), menciones=[cumple.user_id])
