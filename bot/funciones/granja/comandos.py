"""La granja: !granja, !plantar y !cosechar. La lógica y los números están en
bot/funciones/granja/granja.py."""

from bot import textos
from bot.comandos.base import Contexto, comando, miles
from bot.funciones.economia import reglas_economia
from bot.funciones.granja import granja
from bot.funciones.granja.granja import CULTIVOS, SinSitio
from bot.nucleo.tiempo import escribir_duracion


def _parcelas(ctx: Contexto) -> list[str]:
    lineas = []
    for parcela in granja.parcelas(ctx.db, ctx.com_id, ctx.autor_id):
        if parcela.cultivo is None:
            lineas.append(textos.PARCELA_VACIA.format(numero=parcela.numero))
        elif parcela.falta == 0:
            lineas.append(textos.PARCELA_LISTA.format(numero=parcela.numero, cultivo=CULTIVOS[parcela.cultivo].nombre))
        else:
            lineas.append(textos.PARCELA_CRECIENDO.format(numero=parcela.numero, cultivo=CULTIVOS[parcela.cultivo].nombre,
                                                          cuando=escribir_duracion(parcela.falta or 0)))
    return lineas


@comando("granja", mundo="minecraft")
def _granja(ctx: Contexto) -> str:
    semillas = [(c.nombre, miles(c.semillas), escribir_duracion(round(c.horas * 3600)),
                 reglas_economia.MATERIALES[clave].precio) for clave, c in CULTIVOS.items()]
    return textos.granja(textos.nombre(ctx.autor_nick), _parcelas(ctx), semillas)


@comando("plantar", mundo="minecraft")
def _plantar(ctx: Contexto) -> str:
    cultivo = granja.buscar(" ".join(ctx.args)) if ctx.args else None
    if cultivo is None:
        return textos.PLANTAR_FORMATO
    datos = CULTIVOS[cultivo]
    try:
        parcela = granja.plantar(ctx.db, ctx.com_id, ctx.autor_id, cultivo)
    except SinSitio:
        return textos.PLANTAR_SIN_SITIO
    if parcela is None:
        return textos.PLANTAR_POBRE.format(cultivo=datos.nombre, precio=datos.semillas,
                                           tienes=miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))
    return textos.PLANTAR_OK.format(cultivo=datos.nombre, numero=parcela.numero, precio=datos.semillas,
                                    cuando=escribir_duracion(parcela.falta or 0))


@comando("cosechar", mundo="minecraft")
def _cosechar(ctx: Contexto) -> str:
    recogido = granja.cosechar(ctx.db, ctx.com_id, ctx.autor_id)
    if not recogido:
        return textos.COSECHAR_NADA
    return textos.COSECHAR_OK.format(nombre=textos.nombre(ctx.autor_nick), cosas=reglas_economia.describir(recogido))
