"""El registro de comandos de Bigotes. Importar este paquete los registra todos.

Los comandos viven con su función, en bot/funciones/<área>/comandos.py, y se registran con
@comando al importarse. Aquí solo quedan:
- base: el registro, el contexto de cada mensaje y utilidades comunes
- este archivo, que importa cada área (así se registran) y deja a mano lo que usan los eventos
  (comandos.mesa.jugar_mensaje, comandos.jefes.anuncio...)
"""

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
from bot.funciones.ayuda import comandos as ayuda
from bot.funciones.casino import comandos as casino
from bot.funciones.clanes import comandos as clanes
from bot.funciones.coleccion import comandos as coleccion
from bot.funciones.comunidad import comandos as comunidad
from bot.funciones.comunidad.comandos import felicitacion
from bot.funciones.economia import comandos as economia
from bot.funciones.eventos import comandos as actividades
from bot.funciones.eventos.comandos import (
    aviso_evento,
    aviso_recordatorio,
    mensaje_resumen,
    resultado_sorteo,
)
from bot.funciones.expediciones import comandos as expediciones
from bot.funciones.gatito import comandos as gatito
from bot.funciones.granja import comandos as granja
from bot.funciones.jefes import comandos as jefes
from bot.funciones.juegos import comandos as juegos
from bot.funciones.mesa import comandos as mesa
from bot.funciones.moderacion import comandos as moderacion
from bot.funciones.perfil import comandos as perfil
from bot.funciones.perfil.comandos import fondo_de_perfil
from bot.funciones.publicaciones import comandos as publicaciones
from bot.funciones.roleplay import comandos as roleplay
from bot.funciones.salas import comandos as salas
from bot.funciones.staff import comandos as staff
from bot.funciones.staff.comandos import (
    CLAVE_NOVEDADES,
    CLAVE_NOVEDADES_BIGOTES,
    CLAVE_VERSION_NOVEDADES_BIGOTES,
)
from bot.funciones.temporada import comandos as temporada
from bot.funciones.utilidades import comandos as utilidades
from bot.funciones.voz import comandos as voz

#las áreas (su módulo de comandos)
AREAS = [actividades, ayuda, casino, clanes, coleccion, comunidad, economia, expediciones, gatito, granja,
         jefes, juegos, mesa, moderacion, perfil, publicaciones, roleplay, salas, staff, temporada, utilidades, voz]

__all__ = [
    "AREAS", "CLAVE_NOVEDADES", "CLAVE_NOVEDADES_BIGOTES", "CLAVE_VERSION_NOVEDADES_BIGOTES", "COMANDOS",
    "Comando", "Contexto", "Respuesta", "aviso_evento", "aviso_recordatorio", "comando", "felicitacion",
    "fondo_de_perfil", "mensaje_resumen", "objetivo_perfil", "resultado_sorteo", "responder", "separar",
]
