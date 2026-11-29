"""Lógica de los comandos. No depende de la conexión, así que se puede probar sola."""

import asyncio
import random
import time
from dataclasses import dataclass, field
from datetime import date

from bot import cumpleanos, economia, externo, juegos, mantenimiento, ranking, roleplay, textos
from bot.borrados import RegistroBorrados, historial
from bot.db import BaseDeDatos
from bot.encuestas import DURACION as DURACION_ENCUESTA
from bot.encuestas import GestorEncuestas, separar_encuesta
from bot.fotos import descargar_varias
from bot.matrimonio import GestorPropuestas
from bot.sorteos import leer_sorteo, resolver
from bot.tarjetas import DatosPerfil, DatosShip, FilaTop, tarjeta_perfil, tarjeta_ship, tarjeta_top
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
    #propuestas de matrimonio pendientes (solo en memoria)
    propuestas: GestorPropuestas | None = None
    #el cliente general de AltAmino (para leer enlaces) y una función para escribir en otro chat
    cliente: object | None = None
    enviar_a: object | None = None
    #para apagar el bot (lo usa !mantenimiento)
    apagar: object | None = None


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
    texto = _perfil_texto(usuario, nativo, ctx.db.pareja(ctx.com_id, user_id))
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
    pareja = ctx.db.pareja(ctx.com_id, user_id)
    if pareja is not None:
        subtitulo = textos.TARJETA_CASADO.format(pareja=textos.nombre(pareja.pareja_nick))
    #el título comprado en la tienda va delante
    titulo = economia.TIENDA.get(usuario.titulo) if usuario and usuario.titulo else None
    if titulo is not None:
        subtitulo = f"«{titulo.nombre}» · {subtitulo}"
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


def _perfil_texto(usuario, nativo, pareja=None) -> str:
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
        if usuario.esmeraldas:
            filas.append((textos.ETIQUETA_ESMERALDAS, _miles(usuario.esmeraldas)))
        if usuario.titulo in economia.TIENDA:
            filas.insert(0, (textos.ETIQUETA_TITULO, economia.TIENDA[usuario.titulo].nombre))
        if usuario.mascota in economia.TIENDA:
            filas.append((textos.ETIQUETA_MASCOTA, economia.TIENDA[usuario.mascota].nombre))
    if pareja is not None:
        filas.append((textos.ETIQUETA_PAREJA, textos.nombre(pareja.pareja_nick)
                      + " desde el " + _fecha(pareja.desde)))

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
            "esmeraldas": ("esmeraldas", textos.TOP_FILA_ESMERALDAS, "esmeraldas"),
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


async def _nick_de(ctx: Contexto, user_id: str) -> str | None:
    """El nick de alguien: el que conozco, o se lo pregunto a AltAmino."""
    conocido = ctx.db.usuario(ctx.com_id, user_id)
    if conocido and conocido.nickname:
        return conocido.nickname
    if ctx.sub_client is None:
        return None
    try:
        return getattr(await ctx.sub_client.get_user_info(user_id), "nickname", None)
    except Exception:
        return None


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
    nick = await _nick_de(ctx, para)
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


#roleplay
def _registrar_roleplay(nombre: str) -> None:
    """Cada acción de bot/roleplay.py es un comando: !abrazar, !bailar..."""
    con_mencion = nombre in roleplay.CON_MENCION

    async def accion(ctx: Contexto):
        de = textos.nombre(ctx.autor_nick)
        if not con_mencion:
            frase = random.choice(roleplay.SIN_MENCION[nombre][1])
            return textos.roleplay(frase.format(de=de))
        if not ctx.menciones:
            return textos.ROLEPLAY_FORMATO.format(comando=nombre)
        para = ctx.menciones[0]
        if para == ctx.autor_id:
            return textos.ROLEPLAY_A_TI_MISMO
        if ctx.bot_id and para == ctx.bot_id:
            return textos.roleplay(random.choice(roleplay.A_BIGOTES).format(de=de))
        if ctx.db.roleplay_bloqueado(ctx.com_id, para, ctx.autor_id):
            return textos.ROLEPLAY_BLOQUEADO
        frase = random.choice(roleplay.CON_MENCION[nombre][1])
        nombre_para = textos.nombre(await _nick_de(ctx, para))
        texto = textos.roleplay(frase.format(de=de, para=textos.mencion(nombre_para)))
        return Respuesta(texto, menciones=[para])

    comando(nombre)(accion)


for _nombre in roleplay.comandos():
    _registrar_roleplay(_nombre)


@comando("bloquear")
async def _bloquear(ctx: Contexto) -> str:
    if not ctx.menciones or ctx.menciones[0] in (ctx.autor_id, ctx.bot_id):
        return textos.BLOQUEAR_FORMATO
    nick = textos.nombre(await _nick_de(ctx, ctx.menciones[0]))
    ctx.db.bloquear_roleplay(ctx.com_id, ctx.autor_id, ctx.menciones[0])
    return textos.BLOQUEAR_OK.format(nombre=nick)


@comando("desbloquear")
async def _desbloquear(ctx: Contexto) -> str:
    if not ctx.menciones:
        return textos.DESBLOQUEAR_FORMATO
    nick = textos.nombre(await _nick_de(ctx, ctx.menciones[0]))
    if ctx.db.desbloquear_roleplay(ctx.com_id, ctx.autor_id, ctx.menciones[0]):
        return textos.DESBLOQUEAR_OK.format(nombre=nick)
    return textos.DESBLOQUEAR_NO.format(nombre=nick)


#juegos rápidos
@comando("8ball")
def _bola_magica(ctx: Contexto) -> str:
    if not ctx.args:
        return textos.BOLA_FORMATO
    return textos.bola_magica(" ".join(ctx.args), juegos.bola_magica())


@comando("ruleta")
def _ruleta(ctx: Contexto) -> str:
    return textos.ruleta(textos.nombre(ctx.autor_nick), juegos.ruleta())


async def _nick_y_foto(ctx: Contexto, user_id: str) -> tuple[str | None, str | None]:
    """Nick y enlace de la foto de perfil de alguien, preguntando a AltAmino."""
    conocido = ctx.db.usuario(ctx.com_id, user_id)
    nick = conocido.nickname if conocido else None
    foto = None
    if ctx.sub_client is not None:
        try:
            perfil = await ctx.sub_client.get_user_info(user_id)
            nick = getattr(perfil, "nickname", None) or nick
            foto = getattr(perfil, "icon", None)
        except Exception:
            pass
    return nick, foto


@comando("ship")
async def _ship(ctx: Contexto):
    #con dos menciones, esa pareja; con una, quien escribe y el mencionado
    if len(ctx.menciones) >= 2:
        id_a, id_b = ctx.menciones[0], ctx.menciones[1]
    elif len(ctx.menciones) == 1:
        id_a, id_b = ctx.autor_id, ctx.menciones[0]
    else:
        return textos.SHIP_FORMATO
    if id_a == id_b:
        return textos.SHIP_MISMO
    (nick_a, foto_a), (nick_b, foto_b) = await asyncio.gather(
        _nick_y_foto(ctx, id_a), _nick_y_foto(ctx, id_b))
    if id_a == ctx.autor_id:
        nick_a = ctx.autor_nick or nick_a
    nombre_a, nombre_b = textos.nombre(nick_a), textos.nombre(nick_b)
    porcentaje = juegos.compatibilidad(id_a, id_b)
    #con Bigotes la cosa está clara
    if ctx.bot_id in (id_a, id_b):
        porcentaje = 100
    pareja = juegos.nombre_pareja(nombre_a, nombre_b)
    frase = textos.SHIP_BIGOTES if porcentaje == 100 and ctx.bot_id in (id_a, id_b) \
        else juegos.frase_ship(porcentaje)
    texto = textos.ship(nombre_a, nombre_b, porcentaje, juegos.barra(porcentaje), pareja, frase)
    if not ctx.tarjetas:
        return texto
    try:
        foto_a, foto_b, logo = await descargar_varias([foto_a, foto_b, ctx.foto_bot])
        imagen = await asyncio.to_thread(tarjeta_ship, DatosShip(
            nombre_a, nombre_b, porcentaje, pareja, frase, foto_a, foto_b), logo)
    except Exception:
        return texto
    return Respuesta(textos.PIE_SHIP.format(a=nombre_a, b=nombre_b, porcentaje=porcentaje),
                     imagen=imagen, respaldo=texto)


#matrimonio
@comando("casarse")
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
    para_nick = await _nick_de(ctx, para)
    if ctx.db.pareja(ctx.com_id, para) is not None:
        return textos.CASARSE_OTRO_CASADO.format(nombre=textos.nombre(para_nick))
    if ctx.propuestas is None:
        return None
    ctx.propuestas.proponer(ctx.com_id, ctx.autor_id, ctx.autor_nick, para, para_nick)
    return Respuesta(textos.propuesta(textos.nombre(ctx.autor_nick), textos.nombre(para_nick)),
                     menciones=[para])


@comando("aceptar")
def _aceptar(ctx: Contexto):
    propuesta = ctx.propuestas.quitar(ctx.com_id, ctx.autor_id) if ctx.propuestas else None
    if propuesta is None:
        return textos.SIN_PROPUESTA
    de, para = textos.nombre(propuesta.de_nick), textos.nombre(ctx.autor_nick or propuesta.para_nick)
    #puede que mientras tanto uno de los dos se haya casado con otra persona
    if not ctx.db.casar(ctx.com_id, propuesta.de_id, propuesta.de_nick, ctx.autor_id,
                        ctx.autor_nick or propuesta.para_nick):
        return textos.CASARSE_LLEGO_TARDE
    return Respuesta(textos.boda(de, para), menciones=[propuesta.de_id])


@comando("rechazar")
def _rechazar(ctx: Contexto):
    propuesta = ctx.propuestas.quitar(ctx.com_id, ctx.autor_id) if ctx.propuestas else None
    if propuesta is None:
        return textos.SIN_PROPUESTA
    return Respuesta(textos.RECHAZO.format(de=textos.mencion(textos.nombre(propuesta.de_nick)),
                                           para=textos.nombre(ctx.autor_nick)),
                     menciones=[propuesta.de_id])


@comando("divorcio")
def _divorcio(ctx: Contexto) -> str:
    pareja = ctx.db.divorciar(ctx.com_id, ctx.autor_id)
    if pareja is None:
        return textos.DIVORCIO_NO
    return textos.DIVORCIO_OK.format(pareja=textos.nombre(pareja.pareja_nick))


#llevar a Bigotes a otros chats
MAX_CHATS = 20
#tipos de chat de AltAmino: 0 privado, 1 de grupo, 2 público
CHAT_PUBLICO = 2
#tipo de objeto de AltAmino que es un chat, en los enlaces
OBJETO_CHAT = 12


async def _mis_chats(ctx: Contexto) -> list[str]:
    """IDs de los chats donde está Bigotes. get_my_chats de la librería falla (le falta un
    await), así que lo pido yo al servidor."""
    ruta = f"/x{ctx.com_id}/s/chat/thread?type=joined-me&start=0&size=100"
    datos = await (await ctx.sub_client.req.make_async_request("GET", ruta)).json()
    return [c.get("threadId") for c in datos.get("threadList", [])]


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
    try:
        chat = await ctx.sub_client.get_chat(chat_id)
        if getattr(chat, "type", None) != CHAT_PUBLICO:
            return textos.UNETE_NO_PUBLICO
        mis_chats = await _mis_chats(ctx)
        if chat_id in mis_chats:
            return textos.UNETE_YA_ESTOY
        if len(mis_chats) >= MAX_CHATS:
            return textos.UNETE_LLENO.format(maximo=MAX_CHATS)
        await ctx.sub_client.join_chat(chat_id)
    except Exception:
        return textos.UNETE_ERROR
    titulo = getattr(chat, "title", None) or "ese chat"
    if ctx.enviar_a is not None:
        try:
            await ctx.enviar_a(chat_id, textos.SALUDO_UNETE.format(nombre=textos.nombre(ctx.autor_nick)))
        except Exception:
            pass
    return textos.UNETE_OK.format(titulo=titulo)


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


#servicios de fuera
@comando("server")
async def _server(ctx: Contexto) -> str:
    direccion = externo.leer_direccion(ctx.args[0]) if ctx.args else None
    if direccion is None:
        return textos.SERVER_FORMATO
    try:
        estado = await externo.estado_servidor(direccion)
    except Exception:
        return textos.SERVER_ERROR
    if not estado.encendido:
        return textos.SERVER_APAGADO.format(direccion=direccion)
    filas = [("Jugadores", f"{_miles(estado.jugadores)} de {_miles(estado.maximo)}")]
    if estado.version:
        filas.append(("Versión", estado.version))
    if estado.motd:
        filas.append(("Mensaje", estado.motd))
    return textos.servidor(direccion, filas)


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


#los comandos de la economía están en su propio archivo; al importarlo se registran
from bot import comandos_economia  # noqa: E402, F401
