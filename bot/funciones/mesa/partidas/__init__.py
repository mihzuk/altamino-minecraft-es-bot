"""Juegos de mesa y de chat. Cada juego de dos es una clase hija de base.Partida."""

from bot.funciones.mesa.partidas.ajedrez import Ajedrez
from bot.funciones.mesa.partidas.base import GestorPartidas, Jugada, Jugador, Partida
from bot.funciones.mesa.partidas.damas import Damas
from bot.funciones.mesa.partidas.domino import Domino
from bot.funciones.mesa.partidas.duelo import Duelo
from bot.funciones.mesa.partidas.ocholoco import OchoLoco
from bot.funciones.mesa.partidas.tablero import Conecta4, TresEnRaya

#los juegos que se pueden retar con !reto, con los nombres que se aceptan para cada uno
JUEGOS: dict[str, type[Partida]] = {
    "3raya": TresEnRaya, "3enraya": TresEnRaya, "tresenraya": TresEnRaya, "tictactoe": TresEnRaya,
    "conecta4": Conecta4, "4enraya": Conecta4, "conecta": Conecta4,
    "ajedrez": Ajedrez, "chess": Ajedrez,
    "damas": Damas,
    "domino": Domino, "dominó": Domino,
    "ocholoco": OchoLoco, "ocho": OchoLoco, "8loco": OchoLoco,
    "duelo": Duelo, "pelea": Duelo,
}

__all__ = ["JUEGOS", "Ajedrez", "Conecta4", "Damas", "Domino", "Duelo", "OchoLoco", "GestorPartidas", "Jugada", "Jugador", "Partida", "TresEnRaya"]
