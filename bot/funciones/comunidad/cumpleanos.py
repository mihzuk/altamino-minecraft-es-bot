"""Cumpleaños: leer fechas como 15/03 y saber a quién felicitar hoy."""

import calendar
import re
from datetime import date, timedelta

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]

#cuántos días por delante enseña !cumples
DIAS_PROXIMOS = 7

#15/03, 15-03, 15.3 o 15/03/2001 (el año se ignora: nunca se guarda)
_FECHA = re.compile(r"^(\d{1,2})[/.-](\d{1,2})(?:[/.-]\d{2,4})?$")


def leer_fecha(texto: str) -> tuple[int, int] | None:
    """"15/03" -> (15, 3). None si no es una fecha que exista."""
    encontrado = _FECHA.match(texto.strip())
    if not encontrado:
        return None
    dia, mes = int(encontrado.group(1)), int(encontrado.group(2))
    if not 1 <= mes <= 12:
        return None
    #2000 fue bisiesto, así que el 29/02 vale
    if not 1 <= dia <= calendar.monthrange(2000, mes)[1]:
        return None
    return dia, mes


def escribir_fecha(dia: int, mes: int) -> str:
    return f"{dia} de {MESES[mes - 1]}"


def dia_que_toca(dia: int, mes: int, anio: int) -> date:
    """El día en que se celebra ese año: el 29/02 se felicita el 28/02 si el año no es bisiesto."""
    if dia == 29 and mes == 2 and not calendar.isleap(anio):
        dia = 28
    return date(anio, mes, dia)


def es_hoy(dia: int, mes: int, hoy: date) -> bool:
    return dia_que_toca(dia, mes, hoy.year) == hoy


def dias_hasta(dia: int, mes: int, hoy: date) -> int:
    """0 si es hoy, 1 si es mañana... siempre mirando hacia delante."""
    proximo = dia_que_toca(dia, mes, hoy.year)
    if proximo < hoy:
        proximo = dia_que_toca(dia, mes, hoy.year + 1)
    return (proximo - hoy).days


def proximos(cumples, hoy: date, dias: int = DIAS_PROXIMOS):
    """Los cumpleaños de hoy y de los próximos días, del más cercano al más lejano.

    Devuelve (cumple, días que faltan)."""
    cerca = [(c, dias_hasta(c.dia, c.mes, hoy)) for c in cumples]
    cerca = [(c, faltan) for c, faltan in cerca if faltan <= dias]
    return sorted(cerca, key=lambda par: (par[1], (par[0].nickname or "").lower()))


def cuando(faltan: int, hoy: date) -> str:
    if faltan == 0:
        return "hoy"
    if faltan == 1:
        return "mañana"
    dia = hoy + timedelta(days=faltan)
    return escribir_fecha(dia.day, dia.month)
