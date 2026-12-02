"""Las secciones y los comandos que el staff apaga en su comunidad (!comandos apagar casino).

Sirve, por ejemplo, para quitar el casino en una comunidad con gente muy joven o un juego que
llena demasiado el chat. Lo apagado no sale en !ayuda ni en el blog, y quien lo usa recibe un
aviso. Solo se apagan los comandos de las secciones de !ayuda (los de los usuarios): los del
staff, !ayuda y !empezar siempre están, para que siempre se pueda volver a encender todo.
"""

import json
import unicodedata

from bot.funciones.ayuda.textos import SECCIONES_AYUDA
from bot.textos.base import P

CLAVE = "apagados:"


def normalizar(texto: str) -> str:
    """«Economía» como «economia», «!Ruleta» como «ruleta»."""
    sin_tildes = unicodedata.normalize("NFKD", texto.lower().strip().removeprefix(P))
    return "".join(c for c in sin_tildes if not unicodedata.combining(c))


def comandos_de(seccion: str) -> set[str]:
    """Los comandos (sin el !) que salen en una sección de !ayuda."""
    _, _, filas = SECCIONES_AYUDA[seccion]
    return {fila[0].split(" ")[0].removeprefix(P) for fila in filas}


def se_puede_apagar(nombre: str) -> bool:
    """Las secciones de !ayuda y los comandos que salen en ellas."""
    return nombre in SECCIONES_AYUDA or any(nombre in comandos_de(s) for s in SECCIONES_AYUDA)


def guardados(db, com_id) -> list[str]:
    """Lo que el staff ha apagado, tal cual (secciones y comandos)."""
    try:
        return list(json.loads(db.ajuste(CLAVE + str(com_id)) or "[]"))
    except ValueError:
        return []


def de(db, com_id) -> frozenset[str]:
    """Todo lo apagado en la comunidad: las secciones apagadas, los comandos apagados y los
    comandos de esas secciones. Un comando que está en varias secciones se apaga si se apaga
    cualquiera de ellas."""
    apagados = set(guardados(db, com_id))
    for seccion in list(apagados):
        if seccion in SECCIONES_AYUDA:
            apagados |= comandos_de(seccion)
    return frozenset(apagados)


def cambiar(db, com_id, nombre: str, encender: bool) -> bool:
    """Apaga o enciende una sección o un comando. False si no se puede (no existe o es del staff)."""
    if not se_puede_apagar(nombre):
        return False
    actuales = guardados(db, com_id)
    if encender:
        actuales = [n for n in actuales if n != nombre]
    elif nombre not in actuales:
        actuales.append(nombre)
    db.guardar_ajuste(CLAVE + str(com_id), json.dumps(actuales) if actuales else None)
    return True
