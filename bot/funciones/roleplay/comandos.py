"""Roleplay (abrazos, regalos...), bloqueos, matrimonio, el modo rol de AltAmino con su narrador y las fichas de rol."""

import logging
import random

from bot import datos, textos
from bot.amino import api
from bot.comandos.base import (
    Contexto,
    Respuesta,
    comando,
    nick_de,
    pendiente,
    tras_palabras,
)
from bot.funciones.roleplay import fichas

log = logging.getLogger(__name__)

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


#el personaje narrador de cada comunidad (su personaId de AltAmino)
CLAVE_NARRADOR = "narrador:"


def _no_es_anfitrion(error: Exception) -> bool:
    texto = str(error).lower()
    return any(palabra in texto for palabra in ("host", "permission", "anfitri", "forbidden", "403"))


@comando("rol", solo_staff=True)
async def _rol(ctx: Contexto):
    """Enciende o apaga el modo rol del chat: cada miembro puede hablar como su personaje."""
    if ctx.sub_client is None:
        return textos.ROL_SIN_CONEXION
    que = ctx.args[0].lower() if ctx.args else ""
    if que not in ("activar", "desactivar") or not ctx.chat_id:
        return textos.ROL_FORMATO
    activar = que == "activar"
    try:
        await api.modo_rol(ctx.sub_client, ctx.com_id, ctx.chat_id, activar)
    except Exception as error:
        log.warning("No pude cambiar el modo rol del chat %s: %s", ctx.chat_id, error)
        return textos.ROL_NO_ANFITRION if _no_es_anfitrion(error) else textos.ROL_SIN_CONEXION
    return textos.ROL_ACTIVADO if activar else textos.ROL_DESACTIVADO


async def narrador(ctx: Contexto) -> str | None:
    """El personaje narrador de Bigotes en esta comunidad: el apuntado, uno que ya se llame así
    o uno nuevo."""
    assert ctx.sub_client is not None
    guardado = ctx.db.ajuste(CLAVE_NARRADOR + ctx.com_id)
    if guardado:
        return guardado
    personaje_id = next((p.get("personaId") for p in await api.personajes(ctx.sub_client, ctx.com_id)
                         if p.get("name") == textos.NARRADOR), None)
    if personaje_id is None:
        personaje_id = await api.crear_personaje(ctx.sub_client, ctx.com_id, textos.NARRADOR, textos.NARRADOR_BIO)
    if personaje_id:
        ctx.db.guardar_ajuste(CLAVE_NARRADOR + ctx.com_id, personaje_id)
    return personaje_id


@comando("narrar", solo_staff=True)
async def _narrar(ctx: Contexto):
    """Bigotes cuenta lo que le digan con la voz del narrador (un personaje de rol suyo)."""
    if ctx.sub_client is None:
        return textos.ROL_SIN_CONEXION
    texto = tras_palabras(ctx.texto, 0)
    if not texto or not ctx.chat_id:
        return textos.NARRAR_FORMATO
    try:
        personaje_id = await narrador(ctx)
        if personaje_id is None:
            return textos.NARRAR_ERROR
        await api.hablar_como(ctx.sub_client, ctx.com_id, ctx.chat_id, texto, personaje_id)
    except Exception as error:
        log.warning("No pude narrar en el chat %s: %s", ctx.chat_id, error)
        #por si borraron el personaje: la próxima vez se busca (o se crea) otra vez
        ctx.db.guardar_ajuste(CLAVE_NARRADOR + ctx.com_id, "")
        return textos.NARRAR_ERROR
    return None


def _partes(texto: str) -> list[str]:
    """«Lord Bigotes | Raza: gato» o un dato por línea -> ["Lord Bigotes", "Raza: gato"]."""
    lineas = [linea.strip() for linea in texto.splitlines() if linea.strip()]
    if len(lineas) == 1:
        lineas = [parte.strip() for parte in lineas[0].split("|") if parte.strip()]
    return lineas


@comando("ficha")
async def _ficha(ctx: Contexto):
    """Las fichas de rol: crear, editar, ver y borrar personajes."""
    que = ctx.args[0].lower() if ctx.args else ""
    if not que or (ctx.menciones and que.startswith("@")):
        uid = ctx.menciones[0] if ctx.menciones else ctx.autor_id
        nombres = [f.nombre for f in fichas.de(ctx.db, ctx.com_id, uid)]
        dueno = textos.nombre(ctx.autor_nick if uid == ctx.autor_id else await nick_de(ctx, uid))
        return textos.fichas_de(dueno, nombres, propias=uid == ctx.autor_id)
    partes = _partes(tras_palabras(ctx.texto, 1))
    nombre = partes[0] if partes else ""
    if que in ("nueva", "crear"):
        if not nombre:
            return textos.FICHA_FORMATO
        error = fichas.crear(ctx.db, ctx.com_id, ctx.autor_id, nombre)
        if error == "larga":
            return textos.FICHA_LARGA.format(maximo=fichas.MAX_NOMBRE)
        if error == "llenas":
            return textos.FICHA_LLENAS.format(maximo=fichas.MAX_FICHAS)
        if error == "repetida":
            return textos.FICHA_REPETIDA
        return textos.ficha_creada(" ".join(nombre.split()))
    if que == "editar":
        cambios = fichas.leer_campos(partes[1:])
        if not nombre or not cambios:
            return textos.FICHA_CAMPOS_MAL
        editada = fichas.editar(ctx.db, ctx.com_id, ctx.autor_id, nombre, cambios)
        if editada is None:
            return textos.FICHA_NO_ES_TUYA
        return textos.ficha(editada.nombre, textos.nombre(ctx.autor_nick), editada.campos)
    if que == "borrar":
        if not nombre:
            return textos.FICHA_FORMATO
        if not fichas.borrar(ctx.db, ctx.com_id, ctx.autor_id, nombre):
            return textos.FICHA_NO_ES_TUYA
        return textos.FICHA_BORRADA.format(nombre=nombre)
    encontrada = fichas.buscar(ctx.db, ctx.com_id, tras_palabras(ctx.texto, 0).splitlines()[0], ctx.autor_id)
    if encontrada is None:
        return textos.FICHA_NO_EXISTE
    nick = ctx.autor_nick if encontrada.user_id == ctx.autor_id else await nick_de(ctx, encontrada.user_id)
    return textos.ficha(encontrada.nombre, textos.nombre(nick), encontrada.campos)
