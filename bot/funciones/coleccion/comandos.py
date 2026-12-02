"""Comandos de la colección de mobs: !explorar, !coleccion, !mob, !liberar, !intercambiar,
!favorito y el juego de adivinar el mob (!adivina). La lógica y los números están en bot/funciones/coleccion/coleccion.py.
"""

import asyncio
import re

from bot import textos
from bot.amino import fotos
from bot.comandos.base import (
    Contexto,
    Respuesta,
    comando,
    miles,
    nick_de,
    objetivo_perfil,
    pendiente,
)
from bot.dibujo.coleccion import CasillaAlbum, DatosAlbum, DatosMob, tarjeta_album, tarjeta_mob
from bot.funciones.coleccion import coleccion
from bot.funciones.coleccion.coleccion import RAREZAS, Espera, Fallo, Hallazgo
from bot.funciones.mesa.partidas import adivina
from bot.funciones.perfil import apariencia
from bot.funciones.temporada import temporada
from bot.nucleo import tiempo
from bot.nucleo.tiempo import escribir_duracion


async def _con_tarjeta(ctx: Contexto, texto: str, pie: str, dibujar, datos) -> Respuesta | str:
    """La respuesta con su tarjeta si las tarjetas están activadas (y se pudo dibujar)."""
    if not ctx.tarjetas:
        return texto
    try:
        (logo,) = await fotos.descargar_varias([ctx.foto_bot])
        imagen = await asyncio.to_thread(dibujar, datos, logo)
    except Exception:
        return texto
    return Respuesta(pie, imagen=imagen, respaldo=texto)


def _datos_mob(mob: coleccion.Mob, estado: str, pie: str, brillante: bool = False,
               silueta: bool = False, tema: str = "minecraft") -> DatosMob:
    return DatosMob(mob.nombre, mob.icono, mob.rareza, RAREZAS[mob.rareza].nombre, mob.lugar, mob.dato,
                    estado, pie, brillante, silueta, tema)


def _estado(hallazgo: Hallazgo) -> str:
    if hallazgo.nuevo:
        return textos.MOB_NUEVO
    return textos.MOB_REPETIDO.format(copias=hallazgo.copias)


# ---------- !explorar ----------

@comando("explorar", requiere="mobs")
async def _explorar(ctx: Contexto):
    pagar = bool(ctx.args) and ctx.args[0].lower() in ("pagar", "ya")
    dia = tiempo.hoy().isoformat()
    resultado = coleccion.explorar(ctx.db, ctx.com_id, ctx.autor_id, ctx.autor_nick, dia, pagar=pagar,
                                   carpeta=ctx.tema.carpeta)
    if isinstance(resultado, Espera):
        return textos.EXPLORAR_ESPERA.format(
            cuando=escribir_duracion(resultado.hasta - ctx.db.ahora()), precio=coleccion.PRECIO_EXPLORAR,
            quedan=coleccion.MAX_PAGADAS_AL_DIA - resultado.pagadas_hoy)
    if resultado is Fallo.TOPE:
        return textos.EXPLORAR_TOPE.format(maximo=coleccion.MAX_PAGADAS_AL_DIA)
    if resultado is Fallo.POBRE:
        return textos.EXPLORAR_POBRE.format(precio=coleccion.PRECIO_EXPLORAR,
                                            tienes=miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))
    return await _anunciar(ctx, resultado)


async def _anunciar(ctx: Contexto, hallazgo: Hallazgo):
    """Lo que se ha encontrado: la tarjeta del mob y, si toca, la colección completa."""
    mob = hallazgo.mob
    nombre = textos.nombre(ctx.autor_nick)
    lugar = coleccion.LUGARES.get(mob.lugar, mob.lugar)
    progreso = textos.PROGRESO.format(tiene=hallazgo.distintos, total=coleccion.total(ctx.tema.carpeta))
    extra = textos.COLECCION_COMPLETA if hallazgo.completada else ""
    texto = textos.hallazgo(nombre, lugar, mob.nombre, RAREZAS[mob.rareza].nombre, _estado(hallazgo), mob.dato,
                            progreso, hallazgo.brillante) + extra
    pie = textos.PIE_HALLAZGO.format(nombre=nombre, lugar=lugar, mob=mob.nombre,
                                     rareza=RAREZAS[mob.rareza].nombre.lower(),
                                     brillo=textos.BRILLO if hallazgo.brillante else "") + extra
    datos = _datos_mob(mob, _estado(hallazgo), progreso, hallazgo.brillante, tema=ctx.tema.clave)
    return await _con_tarjeta(ctx, texto, pie, tarjeta_mob, datos)


# ---------- !coleccion y !mob ----------

@comando("coleccion", persona=True, requiere="mobs")
async def _coleccion(ctx: Contexto):
    user_id = objetivo_perfil(ctx.menciones, ctx.autor_id)
    nombre = textos.nombre(ctx.autor_nick if user_id == ctx.autor_id else await nick_de(ctx, user_id))
    suya = coleccion.de(ctx.db, ctx.com_id, user_id, ctx.tema.carpeta)
    if not suya:
        return textos.COLECCION_VACIA if user_id == ctx.autor_id else textos.COLECCION_VACIA_OTRO.format(nombre=nombre)
    mobs = coleccion.de_tema(ctx.tema.carpeta).values()
    rarezas = [(r, sum(1 for m in mobs if m.rareza == r and m.clave in suya), sum(1 for m in mobs if m.rareza == r))
               for r in coleccion.ORDEN]
    texto = textos.album(
        nombre, len(suya), coleccion.total(ctx.tema.carpeta),
        [(RAREZAS[r].nombre, [(e.mob.nombre, e.copias, e.brillantes > 0) for e in suya.values() if e.mob.rareza == r],
          todos) for r, _, todos in rarezas])
    casillas = [CasillaAlbum(m.icono, m.rareza, suya[m.clave].copias if m.clave in suya else 0,
                             m.clave in suya and suya[m.clave].brillantes > 0) for m in mobs]
    pie = textos.PIE_COLECCION.format(nombre=nombre, tiene=len(suya), total=coleccion.total(ctx.tema.carpeta))
    return await _con_tarjeta(ctx, texto, pie, tarjeta_album,
                              DatosAlbum(nombre, casillas, rarezas, ctx.tema.clave))


@comando("mob", requiere="mobs")
async def _mob(ctx: Contexto):
    mob = coleccion.buscar(" ".join(ctx.args), ctx.tema.carpeta) if ctx.args else None
    if mob is None:
        return textos.MOB_FORMATO
    entrada = coleccion.de(ctx.db, ctx.com_id, ctx.autor_id, ctx.tema.carpeta).get(mob.clave)
    estado = textos.MOB_TIENES.format(copias=entrada.copias) if entrada else textos.MOB_NO_TIENES
    rareza = RAREZAS[mob.rareza]
    pie = textos.MOB_VALOR.format(valor=rareza.valor)
    texto = textos.ficha_mob(mob.nombre, rareza.nombre, coleccion.LUGARES.get(mob.lugar, mob.lugar), mob.dato,
                             estado, pie)
    datos = _datos_mob(mob, estado, pie, brillante=bool(entrada and entrada.brillantes), silueta=entrada is None,
                       tema=ctx.tema.clave)
    return await _con_tarjeta(ctx, texto, textos.PIE_MOB.format(mob=mob.nombre), tarjeta_mob, datos)


# ---------- !liberar y !favorito ----------

@comando("liberar", requiere="mobs")
def _liberar(ctx: Contexto) -> str:
    palabras = list(ctx.args)
    cantidad: int | None = 1
    if palabras and (palabras[-1].isdigit() or palabras[-1].lower() == "todos"):
        cantidad = None if palabras[-1].lower() == "todos" else int(palabras[-1])
        palabras = palabras[:-1]
    mob = coleccion.buscar(" ".join(palabras), ctx.tema.carpeta) if palabras else None
    if mob is None or cantidad == 0:
        return textos.LIBERAR_FORMATO
    liberados = coleccion.liberar(ctx.db, ctx.com_id, ctx.autor_id, mob, cantidad)
    if liberados is None:
        return textos.LIBERAR_NO.format(mob=mob.nombre)
    cuantos, esmeraldas = liberados
    return textos.LIBERAR_OK.format(cuantos=cuantos, mob=mob.nombre, esmeraldas=miles(esmeraldas),
                                    total=miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))


@comando("favorito", requiere="mobs")
def _favorito(ctx: Contexto) -> str:
    if not ctx.args:
        return textos.FAVORITO_FORMATO
    if ctx.args[0].lower() == "quitar":
        apariencia.poner(ctx.db, ctx.com_id, ctx.autor_id, "favorito", None)
        return textos.FAVORITO_QUITADO
    mob = coleccion.buscar(" ".join(ctx.args), ctx.tema.carpeta)
    if mob is None:
        return textos.MOB_FORMATO
    if mob.clave not in coleccion.de(ctx.db, ctx.com_id, ctx.autor_id, ctx.tema.carpeta):
        return textos.FAVORITO_NO_LO_TIENES.format(mob=mob.nombre)
    apariencia.poner(ctx.db, ctx.com_id, ctx.autor_id, "favorito", mob.clave)
    return textos.FAVORITO_OK.format(mob=mob.nombre)


# ---------- !intercambiar ----------

def _mob_al_final(palabras: list[str], carpeta: str | None) -> coleccion.Mob | None:
    """El mob escrito al final, aunque delante esté el nick: "@Steve gólem de hierro"."""
    for inicio in range(len(palabras)):
        mob = coleccion.buscar(" ".join(palabras[inicio:]), carpeta)
        if mob is not None:
            return mob
    return None


@comando("intercambiar", persona=True, requiere="mobs")
async def _intercambiar(ctx: Contexto):
    """!intercambiar @alguien creeper por enderman: le ofreces tu creeper por su enderman."""
    palabras = list(ctx.args)
    minusculas = [p.lower() for p in palabras]
    if not ctx.menciones or "por" not in minusculas:
        return textos.INTERCAMBIO_FORMATO
    corte = len(minusculas) - 1 - minusculas[::-1].index("por")
    da, pide = _mob_al_final(palabras[:corte], ctx.tema.carpeta), coleccion.buscar(" ".join(palabras[corte + 1:]), ctx.tema.carpeta)
    para = ctx.menciones[0]
    if da is None or pide is None:
        return textos.INTERCAMBIO_FORMATO
    if para == ctx.autor_id:
        return textos.INTERCAMBIO_CONTIGO
    if ctx.bot_id and para == ctx.bot_id:
        return textos.INTERCAMBIO_BIGOTES
    para_nick = await nick_de(ctx, para)
    fallo = coleccion.proponer(ctx.db, ctx.com_id, ctx.autor_id, ctx.autor_nick, para, para_nick, da, pide)
    if fallo == "da":
        return textos.INTERCAMBIO_NO_TIENES.format(mob=da.nombre)
    if fallo == "pide":
        return textos.INTERCAMBIO_NO_TIENE.format(nombre=textos.nombre(para_nick), mob=pide.nombre)
    return Respuesta(textos.INTERCAMBIO_PROPUESTO.format(
        de=textos.nombre(ctx.autor_nick), para=textos.mencion(textos.nombre(para_nick)), da=da.nombre,
        pide=pide.nombre, minutos=coleccion.DURACION_INTERCAMBIO // 60), menciones=[para])


@pendiente(2)
def _responder_intercambio(ctx: Contexto, acepta: bool):
    intercambio = coleccion.quitar_pendiente(ctx.db, ctx.com_id, ctx.autor_id)
    if intercambio is None:
        return None
    de = textos.mencion(textos.nombre(intercambio.de_nick))
    if not acepta:
        return Respuesta(textos.INTERCAMBIO_RECHAZADO.format(de=de, para=textos.nombre(ctx.autor_nick)),
                         menciones=[intercambio.de_id])
    completados = coleccion.hacer(ctx.db, ctx.com_id, intercambio)
    if completados is None:
        return textos.INTERCAMBIO_YA_NO
    texto = textos.INTERCAMBIO_HECHO.format(de=de, para=textos.nombre(ctx.autor_nick), da=intercambio.da.nombre,
                                            pide=intercambio.pide.nombre)
    if completados:
        texto += textos.COLECCION_COMPLETA
    return Respuesta(texto, menciones=[intercambio.de_id])


# ---------- adivina el mob ----------

def _tapar(dato: str, mob: coleccion.Mob) -> str:
    """El dato curioso sin el nombre del mob (para que la pista no dé la respuesta)."""
    for palabra in mob.nombre.split():
        if len(palabra) > 3:
            dato = re.sub(re.escape(palabra[:-1]) + r"\w*", "___", dato, flags=re.IGNORECASE)
    return dato


@comando("adivina", requiere="mobs")
async def _adivina(ctx: Contexto):
    if ctx.adivinanzas is None:
        return textos.ADIVINA_NO_DISPONIBLE
    if ctx.adivinanzas.activa(ctx.chat_id) is not None:
        return textos.ADIVINA_YA
    partida = ctx.adivinanzas.empezar(ctx.chat_id, ctx.com_id, carpeta=ctx.tema.carpeta)
    mob = partida.mob
    lugar = coleccion.LUGARES.get(mob.lugar, mob.lugar)
    texto = textos.ADIVINA_INICIO.format(lugar=lugar, segundos=adivina.CADA_PISTA * (adivina.PISTAS + 1))
    icono = adivina.icono_a_medias(mob.icono, adivina.REVELADO, f"{ctx.chat_id}{partida.empezada}")
    datos = DatosMob(textos.ADIVINA_NOMBRE, icono, "comun", textos.ADIVINA_ETIQUETA, mob.lugar,
                     textos.ADIVINA_DATO.format(lugar=lugar), textos.ADIVINA_ESTADO, tema=ctx.tema.clave)
    return await _con_tarjeta(ctx, texto, texto, tarjeta_mob, datos)


def jugar_adivina(db, gestor, chat_id: str, user_id: str, nick: str | None, texto: str) -> str | None:
    """Un mensaje del chat durante "adivina el mob". None si no es la respuesta."""
    if gestor is None:
        return None
    partida = gestor.intentar(chat_id, texto)
    if partida is None:
        return None
    db.pagar_esmeraldas(partida.com_id, user_id, nick, adivina.PREMIO)
    temporada.sumar(db, partida.com_id, user_id, nick, "adivina")
    return textos.ADIVINA_ACIERTO.format(nombre=textos.nombre(nick), mob=partida.mob.nombre, premio=adivina.PREMIO)


def aviso_adivina(partida: adivina.Adivinanza, fin: bool) -> str:
    """Lo que manda el vigilante: la siguiente pista o, al acabar, cuál era."""
    mob = partida.mob
    if fin:
        return textos.ADIVINA_FIN.format(mob=mob.nombre)
    if partida.pistas == 1:
        return textos.ADIVINA_PISTA.format(pista=_tapar(mob.dato, mob))
    return textos.ADIVINA_PISTA.format(pista=textos.ADIVINA_LETRAS.format(
        rareza=RAREZAS[mob.rareza].nombre.lower(), letra=mob.nombre[0], letras=len(mob.nombre)))
