"""Voz de Bigotes: !voz dice lo que se le escribe en una nota de voz y !voces enseña las voces.

Viene apagada: se enciende por comunidad con !config voz si. Para que no se abuse ni lo baneen:
el texto pasa por el filtro (bot/funciones/voz/filtro.py), es corto, cada persona espera un poco
entre nota y nota y hay un máximo de notas al día por comunidad.
"""

import logging
import time

from bot import textos
from bot.comandos.base import Contexto, Respuesta, comando
from bot.funciones.moderacion import moderacion
from bot.funciones.voz import filtro, sintesis, voces
from bot.nucleo import tiempo

log = logging.getLogger(__name__)

MAXIMO_LETRAS = 200
#segundos que espera cada persona entre una nota de voz y la siguiente
ESPERA_PERSONA = 60
NOTAS_AL_DIA = 40

#(comunidad, persona) -> cuándo pidió su última nota de voz. En memoria: si Bigotes se reinicia,
#solo se pierde la espera de un minuto
_ultima_nota: dict[tuple[str, str], float] = {}


def olvidar() -> None:
    """Borra las esperas entre notas (para las pruebas)."""
    _ultima_nota.clear()


def notas_hoy(db, com_id: str, hoy: str) -> int:
    """Cuántas notas de voz ha pedido hoy esa comunidad."""
    dia, _, veces = (db.ajuste(f"voz-notas:{com_id}") or "").partition("|")
    return int(veces) if dia == hoy and veces.isdigit() else 0


def _sumar_nota(db, com_id: str, hoy: str) -> None:
    db.guardar_ajuste(f"voz-notas:{com_id}", f"{hoy}|{notas_hoy(db, com_id, hoy) + 1}")


def _elegir_voz(args: list[str]) -> tuple[voces.Voz, list[str]]:
    """La voz pedida (si la primera palabra es una voz y hay algo más que decir) y el resto."""
    if len(args) > 1 and (nombre := voces.buscar(args[0])) is not None:
        return voces.VOCES[nombre], args[1:]
    return voces.VOCES[voces.POR_DEFECTO], args


@comando("voces")
def _voces(ctx: Contexto) -> str:
    return textos.VOCES_LISTA


@comando("voz")
async def _voz(ctx: Contexto) -> str | Respuesta:
    if ctx.ajustes is None or not ctx.ajustes.si("voz"):
        return textos.VOZ_APAGADA
    if not ctx.args:
        return textos.VOZ_USO
    if len(ctx.args) == 1 and ctx.args[0].lower() == "voces":
        return textos.VOCES_LISTA
    voz, palabras = _elegir_voz(ctx.args)
    texto = " ".join(palabras)
    if len(texto) > MAXIMO_LETRAS:
        return textos.VOZ_LARGO.format(maximo=MAXIMO_LETRAS)
    if filtro.que_no_dice(texto, moderacion.palabras_prohibidas(ctx.db, ctx.com_id)) is not None:
        return textos.VOZ_NO_LO_DIGO
    ahora = time.time()
    clave = (str(ctx.com_id), ctx.autor_id)
    if (falta := ESPERA_PERSONA - (ahora - _ultima_nota.get(clave, 0.0))) > 0:
        return textos.VOZ_ESPERA.format(segundos=int(falta) + 1)
    hoy = tiempo.hoy().isoformat()
    if notas_hoy(ctx.db, ctx.com_id, hoy) >= NOTAS_AL_DIA:
        return textos.VOZ_LIMITE.format(limite=NOTAS_AL_DIA)
    #cuentan desde que se piden al servicio de voces, salgan bien o mal
    _ultima_nota[clave] = ahora
    _sumar_nota(ctx.db, ctx.com_id, hoy)
    try:
        audio = await sintesis.nota_de_voz(texto, voz)
    except Exception as error:
        log.warning("No pude hacer la nota de voz en %s: %s", ctx.com_id, error)
        return textos.VOZ_FALLO
    respaldo = textos.VOZ_RESPALDO.format(texto=texto)
    return Respuesta(respaldo, audio=audio, respaldo=respaldo)
