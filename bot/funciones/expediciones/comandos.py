"""Expediciones: !expedicion (zona) y !elegir a/b. La lógica está en bot/funciones/expediciones/expediciones.py."""

from bot import textos
from bot.comandos.base import Contexto, comando
from bot.funciones.coleccion import coleccion
from bot.funciones.economia import reglas_economia
from bot.funciones.expediciones import expediciones
from bot.funciones.expediciones.expediciones import EnCurso, NoPuede
from bot.nucleo.tiempo import escribir_duracion


def _encuentro(estado: EnCurso) -> str:
    opciones = [(letra, o["texto"]) for letra, o in zip(expediciones.LETRAS, estado.encuentro["opciones"], strict=False)]
    return textos.encuentro(estado.paso + 1, expediciones.ENCUENTROS, estado.encuentro["texto"], opciones)


@comando("expedicion", mundo="minecraft")
def _expedicion(ctx: Contexto) -> str:
    if not ctx.args:
        estado = expediciones.actual(ctx.db, ctx.com_id, ctx.autor_id)
        if estado is not None:
            return _encuentro(estado)
        return textos.lista_expediciones(
            [(z.clave, z.nombre, reglas_economia.HERRAMIENTAS[z.requisito].nombre if z.requisito else None,
              escribir_duracion(round(z.horas * 3600))) for z in expediciones.zonas().values()])
    zona = expediciones.buscar(ctx.args[0])
    if zona is None:
        return textos.EXPEDICION_FORMATO
    salida = expediciones.empezar(ctx.db, ctx.com_id, ctx.autor_id, zona, ctx.db.herramientas(ctx.com_id, ctx.autor_id))
    if isinstance(salida, NoPuede):
        if salida.motivo == "en_curso":
            return textos.EXPEDICION_EN_CURSO
        if salida.motivo == "requisito":
            return textos.EXPEDICION_REQUISITO.format(zona=zona.nombre,
                                                      herramienta=reglas_economia.HERRAMIENTAS[salida.requisito or ""].nombre)
        return textos.EXPEDICION_ESPERA.format(zona=zona.nombre, cuando=escribir_duracion(salida.segundos))
    return textos.EXPEDICION_SALE.format(nombre=textos.nombre(ctx.autor_nick), zona=zona.nombre) + "\n" + _encuentro(salida)


@comando("elegir", mundo="minecraft")
def _elegir(ctx: Contexto) -> str:
    if expediciones.actual(ctx.db, ctx.com_id, ctx.autor_id) is None:
        return textos.EXPEDICION_NINGUNA
    resultado = expediciones.elegir(ctx.db, ctx.com_id, ctx.autor_id, ctx.autor_nick, ctx.args[0] if ctx.args else "")
    if resultado is None:
        return textos.ELEGIR_FORMATO
    lineas = [resultado.texto]
    ganado = expediciones.Botin(resultado.esmeraldas, resultado.materiales)
    if not ganado.vacio():
        lineas.append(textos.EXPEDICION_GANAS.format(cosas=expediciones.describir(ganado)))
    if resultado.mob is not None:
        lineas.append(textos.EXPEDICION_MOB.format(mob=resultado.mob.mob.nombre,
                                                   rareza=coleccion.RAREZAS[resultado.mob.mob.rareza].nombre.lower()))
    if resultado.siguiente is not None:
        return textos.paso_expedicion(lineas) + "\n" + _encuentro(resultado.siguiente)
    final = textos.EXPEDICION_HUIDA if resultado.huida else textos.EXPEDICION_VUELTA
    #al volver (o huir) siempre se entrega lo que llevaba
    assert resultado.entregado is not None
    lineas.append(final.format(cosas=expediciones.describir(resultado.entregado)))
    return textos.paso_expedicion(lineas)
