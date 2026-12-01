"""!ayuda, cada sección de la ayuda, la ayuda del staff y los primeros pasos (!empezar)."""


from bot import textos
from bot.comandos.base import (
    COMANDOS,
    Contexto,
    comando,
    miles,
)
from bot.funciones.ayuda import tutorial


@comando("empezar")
def _empezar(ctx: Contexto) -> str:
    """Los primeros pasos con Bigotes: se marcan solos al hacerlos, y al acabar hay premio."""
    if tutorial.cobrar(ctx.db, ctx.com_id, ctx.autor_id, ctx.autor_nick):
        return textos.TUTORIAL_PREMIO.format(premio=miles(tutorial.PREMIO))
    if tutorial.terminado(ctx.db, ctx.com_id, ctx.autor_id):
        return textos.TUTORIAL_HECHO
    pasos = [(paso.texto, paso.comando, hecho) for paso, hecho in tutorial.progreso(ctx.db, ctx.com_id, ctx.autor_id)]
    return textos.tutorial(textos.nombre(ctx.autor_nick), pasos, miles(tutorial.PREMIO))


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
