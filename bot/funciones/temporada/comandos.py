"""La temporada (!temporada) y los mensajes del pase y del cierre de cada mes. La lógica está en
bot/funciones/temporada/temporada.py."""

from bot import textos
from bot.comandos.base import Contexto, Respuesta, comando, miles
from bot.funciones.economia.reglas_economia import TIENDA
from bot.funciones.temporada import temporada


@comando("temporada")
def _temporada(ctx: Contexto) -> str:
    mios = temporada.puntos(ctx.db, ctx.com_id, ctx.autor_id)
    siguiente = temporada.siguiente(mios)
    if siguiente is None:
        meta = textos.PASE_COMPLETO
    else:
        meta = textos.PASE_SIGUIENTE.format(faltan=miles(siguiente.puntos - mios), premio=_premio(siguiente))
    tabla = [(textos.nombre(nick), miles(p)) for _, nick, p in temporada.clasificacion(ctx.db, ctx.com_id, 10)]
    pase = [(miles(n.puntos), _premio(n), mios >= n.puntos) for n in temporada.PASE]
    return textos.ficha_temporada(temporada.nombre(temporada.actual()), temporada.dias_que_quedan(), miles(mios),
                                  meta, pase, tabla, list(temporada.PUNTOS.items()),
                                  [miles(e) for e in temporada.PODIO])


def _premio(nivel: temporada.Nivel) -> str:
    if nivel.articulo:
        return textos.PREMIO_ARTICULO.format(nombre=TIENDA[nivel.articulo].nombre)
    return textos.PREMIO_ESMERALDAS.format(esmeraldas=miles(nivel.esmeraldas))


def cobros(nombre: str, lista: list[temporada.Cobro]) -> list[str]:
    """Los mensajes de los premios del pase que alguien acaba de cobrar."""
    mensajes = []
    for cobro in lista:
        premio = (textos.PREMIO_ARTICULO.format(nombre=TIENDA[cobro.articulo].nombre) if cobro.articulo
                  else textos.PREMIO_ESMERALDAS.format(esmeraldas=miles(cobro.esmeraldas)))
        mensajes.append(textos.PASE_COBRADO.format(nombre=nombre, puntos=miles(cobro.nivel.puntos), premio=premio))
    return mensajes


def anuncio_cierre(cierre: temporada.Cierre) -> Respuesta:
    """El podio de una temporada que acaba de terminar, mencionando a los ganadores."""
    podio = [(textos.nombre(nick), miles(puntos), miles(premio)) for _, nick, puntos, premio in cierre.podio]
    return Respuesta(textos.cierre_temporada(temporada.nombre(cierre.temporada), podio),
                     menciones=[user_id for user_id, _, _, _ in cierre.podio])
