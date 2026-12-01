"""Base de datos del bot (SQLite). Guarda lo que el bot necesita recordar entre arranques.

BaseDeDatos junta la conexión y las consultas de cada área (un archivo por área). Las funciones
nuevas llevan sus consultas en su propio módulo de bot/funciones/<área>/ (como eventos/agenda.py), usando
db.fila, db.filas y db.ejecutar, para que este paquete no vuelva a crecer sin límite.
"""

from bot.nucleo.db.actividades import ConsultasActividades, Recordatorio, Sorteo
from bot.nucleo.db.comunidad import ConsultasComunidad, Cumple
from bot.nucleo.db.conexion import Conexion
from bot.nucleo.db.economia import ConsultasEconomia, Oferta
from bot.nucleo.db.migraciones import MIGRACIONES
from bot.nucleo.db.social import ConsultasSociales, Pareja
from bot.nucleo.db.usuarios import ConsultasUsuarios, Usuario


class BaseDeDatos(ConsultasEconomia, ConsultasUsuarios, ConsultasActividades, ConsultasComunidad,
                  ConsultasSociales, Conexion):
    """La base de datos entera: la conexión más las consultas de todas las áreas."""


__all__ = ["MIGRACIONES", "BaseDeDatos", "Cumple", "Oferta", "Pareja", "Recordatorio", "Sorteo", "Usuario"]
