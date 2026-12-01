"""Bigotes como mascota de la comunidad: !gatito (cómo está), !alimentar, !jugar y !cepillar.
La lógica y los números están en bot/sistemas/gatito.py."""

import random

from bot import textos
from bot.comandos.base import Contexto, comando
from bot.nucleo.tiempo import escribir_duracion
from bot.sistemas import gatito, reglas_economia
from bot.sistemas.gatito import Espera


def _barras(estado: gatito.Estado) -> list[tuple[str, str]]:
    return [(nombre, textos.barra(round(getattr(estado, cosa)), 100))
            for nombre, cosa in (("Comida", "comida"), ("Ánimo", "animo"), ("Pelo", "pelo"))]


@comando("gatito")
def _gatito(ctx: Contexto) -> str:
    estado = gatito.estado(ctx.db, ctx.com_id)
    mejores = [(textos.nombre(nick), veces) for _, nick, veces in gatito.cuidadores(ctx.db, ctx.com_id, 3)]
    return textos.estado_gatito(random.choice(textos.HUMOR_GATITO[estado.humor]), _barras(estado),
                                gatito.BONO_DIARIO if estado.feliz else 0, mejores)


def _registrar(cuidado: str) -> None:
    def accion(ctx: Contexto) -> str:
        hecho = gatito.cuidar(ctx.db, ctx.com_id, ctx.autor_id, ctx.autor_nick, cuidado)
        if isinstance(hecho, Espera):
            return textos.GATITO_ESPERA[cuidado].format(cuando=escribir_duracion(hecho.segundos))
        if hecho is None:
            return textos.GATITO_SIN_PESCADO
        frase = random.choice(textos.GATITO_CUIDADOS[cuidado]).format(
            nombre=textos.nombre(ctx.autor_nick),
            pescado=reglas_economia.MATERIALES[hecho.pescado].nombre.lower() if hecho.pescado else "")
        cosa, _ = gatito.CUIDADOS[cuidado]
        nuevo = textos.barra(round(getattr(hecho.despues, cosa)), 100)
        animado = hecho.despues.feliz and not hecho.antes.feliz
        return textos.cuidado_gatito(frase, textos.NOMBRES_CUIDADO[cosa], nuevo, hecho.premio, animado,
                                     gatito.BONO_DIARIO)

    comando(cuidado)(accion)


for _cuidado in gatito.CUIDADOS:
    _registrar(_cuidado)
