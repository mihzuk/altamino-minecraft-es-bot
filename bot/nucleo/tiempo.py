"""Leer y escribir duraciones ("30m", "2h", "1d", "1h30m"...) y la hora de la comunidad.

La hora (cumpleaños, !diario, misiones, fechas del perfil) es la de la zona de BOT_ZONA_HORARIA,
no la del ordenador donde corre el bot: en un servidor suele ser UTC.
"""

import re
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

#la zona horaria de la comunidad; None = la del ordenador
_zona: ZoneInfo | None = None


def usar_zona(nombre: str | None) -> None:
    """Fija la zona horaria (por ejemplo "America/Bogota"). Vacío = la del ordenador."""
    global _zona
    _zona = ZoneInfo(nombre) if nombre else None


def ahora() -> datetime:
    return datetime.now(_zona) if _zona else datetime.now()


def hoy() -> date:
    return ahora().date()


def fecha(segundos: float, formato: str = "%d/%m/%Y") -> str:
    """Un momento (en segundos) escrito con la hora de la comunidad."""
    return datetime.fromtimestamp(segundos, _zona).strftime(formato)

SEGUNDOS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
#como mucho una semana
MAXIMO = 7 * 86400

_FORMATO = re.compile(r"^(?:\d+[smhd])+$")
_PARTE = re.compile(r"(\d+)([smhd])")


def leer_duracion(texto: str | None, minimo: int = 60) -> int | None:
    """"1h30m" -> 5400 segundos. None si no se entiende, es menos del mínimo o pasa de una semana."""
    if not texto:
        return None
    texto = texto.strip().lower()
    if not _FORMATO.match(texto):
        return None
    total = sum(int(numero) * SEGUNDOS[unidad] for numero, unidad in _PARTE.findall(texto))
    if total < minimo or total > MAXIMO:
        return None
    return total


def escribir_duracion(segundos: float) -> str:
    """5400 -> "1 h 30 min". Para decir cuánto falta o cuánto lleva algo."""
    #si ya ha pasado (por ejemplo, un sorteo vencido que aún no se ha cerrado)
    if segundos <= 0:
        return "0 min"
    minutos = int(segundos // 60)
    horas, minutos = divmod(minutos, 60)
    dias, horas = divmod(horas, 24)
    #sin ceros de relleno: "1 h", no "1 h 0 min"
    if dias:
        return f"{dias} d {horas} h" if horas else f"{dias} d"
    if horas:
        return f"{horas} h {minutos} min" if minutos else f"{horas} h"
    return f"{max(minutos, 1)} min"


def leer_fecha_iso(texto) -> float | None:
    """Las fechas de AltAmino ("2026-11-29T10:00:00Z") en segundos. None si no se entiende."""
    if not texto:
        return None
    try:
        fecha = datetime.fromisoformat(str(texto).replace("Z", "+00:00"))
    except ValueError:
        return None
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=UTC)
    return fecha.timestamp()


DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]


def fecha_larga(segundos: float) -> str:
    """1764982800 -> "viernes 5 de diciembre a las 20:00", con la hora de la comunidad."""
    momento = datetime.fromtimestamp(segundos, _zona)
    return (f"{DIAS_SEMANA[momento.weekday()]} {momento.day} de {MESES[momento.month - 1]} "
            f"a las {momento:%H:%M}")
