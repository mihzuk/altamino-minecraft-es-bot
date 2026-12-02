"""Las secciones de !ayuda que hay en cada comunidad, según su tema.

Cada sección enseña solo los comandos disponibles allí (comandos.base.disponible: los generales y
los del mundo del tema). Una sección que se queda sin comandos no sale: en Sonic no hay jefes ni
colección de mobs, y nadie tiene que acordarse de quitarlas.
"""

from bot.comandos.base import disponible
from bot.funciones.ayuda.textos import SECCION_STAFF, SECCIONES_AYUDA, indice
from bot.nucleo.temas import MINECRAFT, Tema
from bot.textos.base import P

Seccion = tuple[str, str, list[tuple[str, str]]]


def _filtrar(seccion: Seccion, tema: Tema, apagados: frozenset[str] = frozenset()) -> Seccion:
    """Solo los comandos del tema que no estén apagados, y con sus palabras ya puestas: los
    títulos se escriben luego en versalitas (ᴍᴏʙꜱ) y ahí el tema ya no los reconocería."""
    titulo, de_que_va, filas = seccion
    return (tema.adaptar(titulo), tema.adaptar(de_que_va),
            [(tema.adaptar(comando), tema.adaptar(texto)) for comando, texto in filas
             if disponible(comando, tema) and comando.split(" ")[0].removeprefix(P) not in apagados])


def secciones_de(tema: Tema = MINECRAFT, apagados: frozenset[str] = frozenset()) -> dict[str, Seccion]:
    """Las secciones de !ayuda de una comunidad, con solo sus comandos (sin las vacías ni las
    que el staff ha apagado con !comandos)."""
    filtradas = {clave: _filtrar(seccion, tema, apagados) for clave, seccion in SECCIONES_AYUDA.items()
                 if clave not in apagados}
    return {clave: seccion for clave, seccion in filtradas.items() if seccion[2]}


def seccion_staff(tema: Tema = MINECRAFT) -> Seccion:
    return _filtrar(SECCION_STAFF, tema)


def indice_de(staff: bool, tema: Tema = MINECRAFT, apagados: frozenset[str] = frozenset()) -> str:
    """El índice de !ayuda de una comunidad."""
    return indice(list(secciones_de(tema, apagados)), staff)
