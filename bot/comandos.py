"""Lógica de los comandos. No depende de la conexión, así que se puede probar sola."""

import random
import time
from dataclasses import dataclass, field

from bot import textos
from bot.db import BaseDeDatos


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


@dataclass(frozen=True)
class Comando:
    accion: object
    solo_staff: bool = False
    #si es True, antes de responder se consulta en AltAmino el perfil de quien se mira
    perfil_nativo: bool = False


COMANDOS: dict[str, Comando] = {}


def comando(nombre: str, solo_staff: bool = False, perfil_nativo: bool = False):
    """Registra una función como comando: @comando("dado")."""

    def registrar(funcion):
        COMANDOS[nombre] = Comando(funcion, solo_staff, perfil_nativo)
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


def _duracion(segundos: float) -> str:
    minutos = int(segundos // 60)
    horas, minutos = divmod(minutos, 60)
    dias, horas = divmod(horas, 24)
    if dias:
        return f"{dias} d {horas} h"
    if horas:
        return f"{horas} h {minutos} min"
    return f"{minutos} min"


@comando("ayuda")
def _ayuda(ctx: Contexto) -> str:
    if ctx.es_staff:
        return "\n".join((textos.AYUDA_CUERPO, textos.AYUDA_STAFF, textos.AYUDA_CIERRE))
    return textos.AYUDA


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
def _perfil(ctx: Contexto) -> str:
    user_id = objetivo_perfil(ctx.menciones, ctx.autor_id)
    #easter egg: si le piden su propio perfil
    if ctx.bot_id and user_id == ctx.bot_id:
        return textos.PERFIL_YO
    usuario = ctx.db.usuario(ctx.com_id, user_id)
    nativo = ctx.perfil_nativo
    if usuario is None and nativo is None:
        return textos.PERFIL_DESCONOCIDO

    filas = []
    #nivel y reputación de AltAmino, si se pudieron consultar
    if nativo is not None and getattr(nativo, "level", None) is not None:
        filas.append((textos.ETIQUETA_NIVEL, str(nativo.level)))
    if nativo is not None and getattr(nativo, "reputation", None) is not None:
        filas.append((textos.ETIQUETA_REPUTACION, _miles(int(nativo.reputation))))
    #lo que ha visto Bigotes
    if usuario is not None:
        filas.append((textos.ETIQUETA_MENSAJES, str(usuario.mensajes)))
        filas.append((textos.ETIQUETA_DESDE, "el " + _fecha(usuario.primera_vez)))

    nombre = (usuario and usuario.nickname) or getattr(nativo, "nickname", None)
    return textos.perfil(nombre or textos.NOMBRE_POR_DEFECTO, filas)


@comando("estado", solo_staff=True)
def _estado(ctx: Contexto) -> str:
    return textos.ESTADO.format(
        tiempo=_duracion(time.time() - ctx.encendido_desde),
        comandos=ctx.comandos_respondidos,
        usuarios=ctx.db.contar_usuarios(ctx.com_id),
    )
