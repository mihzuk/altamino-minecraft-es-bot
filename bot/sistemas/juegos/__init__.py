"""Juegos de mesa y de chat. Cada juego de dos es una clase hija de base.Partida."""

from bot.sistemas.juegos.ajedrez import Ajedrez
from bot.sistemas.juegos.base import GestorPartidas, Jugada, Jugador, Partida
from bot.sistemas.juegos.damas import Damas
from bot.sistemas.juegos.duelo import Duelo
from bot.sistemas.juegos.tablero import Conecta4, TresEnRaya

#los juegos que se pueden retar con !reto, con los nombres que se aceptan para cada uno
JUEGOS: dict[str, type[Partida]] = {
    "3raya": TresEnRaya, "3enraya": TresEnRaya, "tresenraya": TresEnRaya, "tictactoe": TresEnRaya,
    "conecta4": Conecta4, "4enraya": Conecta4, "conecta": Conecta4,
    "ajedrez": Ajedrez, "chess": Ajedrez,
    "damas": Damas,
    "duelo": Duelo, "pelea": Duelo,
}

__all__ = ["JUEGOS", "Ajedrez", "Conecta4", "Damas", "Duelo", "GestorPartidas", "Jugada", "Jugador", "Partida", "TresEnRaya"]
