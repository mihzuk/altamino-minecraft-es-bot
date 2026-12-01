"""Los comandos de Bigotes, repartidos por áreas. Importar este paquete los registra todos.

Cada módulo registra sus comandos con @comando al importarse:
- base: el registro, el contexto de cada mensaje y utilidades comunes
- ayuda, comunidad, perfil (y cómo se ve), juegos, roleplay, actividades (encuestas, sorteos y
  recordatorios), economia, coleccion (de mobs),
  jefes, gatito (Bigotes como mascota), granja, expediciones,
  temporada, clanes, staff y moderacion
"""

from bot.comandos import (  # noqa: F401
    actividades,
    ayuda,
    casino,
    clanes,
    coleccion,
    comunidad,
    economia,
    expediciones,
    gatito,
    granja,
    jefes,
    juegos,
    mesa,
    moderacion,
    perfil,
    roleplay,
    staff,
    temporada,
    utilidades,
)
from bot.comandos.actividades import (
    aviso_evento,
    aviso_recordatorio,
    mensaje_resumen,
    resultado_sorteo,
)
from bot.comandos.base import (
    COMANDOS,
    Comando,
    Contexto,
    Respuesta,
    comando,
    objetivo_perfil,
    responder,
    separar,
)
from bot.comandos.comunidad import felicitacion
from bot.comandos.perfil import fondo_de_perfil
from bot.comandos.staff import CLAVE_NOVEDADES

__all__ = [
    "CLAVE_NOVEDADES", "COMANDOS", "aviso_evento", "mensaje_resumen", "Comando", "Contexto", "Respuesta", "aviso_recordatorio", "comando",
    "felicitacion", "fondo_de_perfil", "objetivo_perfil", "resultado_sorteo", "responder", "separar",
]
