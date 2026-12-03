"""Logros: insignias que se desbloquean solas (100 mensajes, 10 aciertos de trivia, casarse...).

El catálogo está en bot/datos/logros.json: cada logro tiene un tipo (qué se mide), una meta y
el icono con el que se ve como insignia en el perfil (los iconos están en bot/dibujo/iconos.py).
Los que dependen de una función dicen qué comando necesitan ("requiere": "craftear") y, si son de
un mundo concreto, cuál ("mundo": "minecraft"): en una comunidad sin esa función no salen ni se
consiguen. "completa": true es «completar la colección»: su meta es lo que tenga la colección del
tema (40 mobs en Minecraft, 31 personajes en Sonic).
Después de cada mensaje se miran solo los logros que esa persona aún no tiene.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING

from bot import datos

if TYPE_CHECKING:
    from bot.nucleo.temas import Tema


@dataclass(frozen=True)
class Logro:
    clave: str
    nombre: str
    descripcion: str
    tipo: str
    meta: int
    icono: str
    #el comando de la función que necesita y el mundo del que es (None: en todas las comunidades)
    requiere: str | None = None
    mundo: str | None = None
    #si es «completar la colección» (la meta es el tamaño de la colección del tema)
    completa: bool = False

    def hay_en(self, tema: Tema) -> bool:
        """Si se puede conseguir en una comunidad con ese tema."""
        from bot.comandos.base import disponible
        if self.mundo is not None and self.mundo not in tema.mundos:
            return False
        return self.requiere is None or disponible(self.requiere, tema)

    def meta_en(self, tema: Tema | None) -> int:
        if not self.completa:
            return self.meta
        from bot.funciones.coleccion import coleccion
        return coleccion.total(tema.carpeta if tema is not None else None) or self.meta


@cache
def _catalogo() -> tuple[Logro, ...]:
    return tuple(Logro(**logro) for logro in datos.cargar("logros")["logros"])


def catalogo(tema: Tema | None = None) -> list[Logro]:
    """Los logros; con un tema, solo los que se pueden conseguir en esa comunidad."""
    return [logro for logro in _catalogo() if tema is None or logro.hay_en(tema)]


def _normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto.lower().strip())
    return "".join(c for c in sin_tildes if not unicodedata.combining(c)).replace(" ", "-")


def buscar(texto: str, tema: Tema | None = None) -> Logro | None:
    """Un logro por su clave o su nombre (también como se dice en el tema de la comunidad), sin
    importar tildes ni mayúsculas."""
    buscado = _normalizar(texto)
    for logro in _catalogo():
        nombres = {logro.clave, _normalizar(logro.nombre)}
        if tema is not None:
            nombres.add(_normalizar(tema.adaptar(logro.nombre)))
        if buscado in nombres:
            return logro
    return None


#cómo se mide cada tipo de logro: una consulta que devuelve un número para (comunidad, usuario)
_MEDIDAS = {
    "mensajes": "SELECT mensajes AS n FROM usuarios WHERE com_id = ? AND user_id = ?",
    "trivia": "SELECT aciertos_trivia AS n FROM usuarios WHERE com_id = ? AND user_id = ?",
    "gracias": "SELECT gracias AS n FROM usuarios WHERE com_id = ? AND user_id = ?",
    "esmeraldas": "SELECT esmeraldas AS n FROM usuarios WHERE com_id = ? AND user_id = ?",
    "herramientas": "SELECT COUNT(*) AS n FROM herramientas WHERE com_id = ? AND user_id = ?",
    "racha": "SELECT racha AS n FROM diario WHERE com_id = ? AND user_id = ?",
    "casado": "SELECT COUNT(*) AS n FROM parejas WHERE com_id = ? AND user_id = ?",
    "eventos": "SELECT COUNT(*) AS n FROM eventos_asistentes a JOIN eventos e ON e.id = a.evento_id "
               "WHERE e.com_id = ? AND a.user_id = ?",
    "coleccion": "SELECT COUNT(*) AS n FROM coleccion WHERE com_id = ? AND user_id = ? AND cantidad + brillantes > 0",
    "brillantes": "SELECT COUNT(*) AS n FROM coleccion WHERE com_id = ? AND user_id = ? AND brillantes > 0",
    "podio": "SELECT COUNT(*) AS n FROM temporada_podio WHERE com_id = ? AND user_id = ? AND puesto BETWEEN 1 AND 3",
    "cosechas": "SELECT veces AS n FROM granja_cosechas WHERE com_id = ? AND user_id = ?",
    "gatito": "SELECT veces AS n FROM gatito_cuidados WHERE com_id = ? AND user_id = ?",
    "jefes": "SELECT COUNT(*) AS n FROM jefe_luchadores l JOIN jefes j ON j.id = l.jefe_id "
             "WHERE j.com_id = ? AND l.user_id = ? AND j.estado = 'vencido' AND l.dano > 0",
    "dragon": "SELECT COUNT(*) AS n FROM jefe_luchadores l JOIN jefes j ON j.id = l.jefe_id "
              "WHERE j.com_id = ? AND l.user_id = ? AND j.estado = 'vencido' AND l.dano > 0 AND j.jefe = 'dragon'",
}


def medir(db, com_id, user_id: str, tipo: str) -> int:
    fila = db.fila(_MEDIDAS[tipo], (str(com_id), user_id))
    return int(fila["n"] or 0) if fila else 0


def conseguidos(db, com_id, user_id: str) -> set[str]:
    filas = db.filas("SELECT clave FROM logros WHERE com_id = ? AND user_id = ?", (str(com_id), user_id))
    return {f["clave"] for f in filas}


def recientes(db, com_id, user_id: str, cantidad: int) -> list[str]:
    """Las claves de sus últimos logros, del más nuevo al más viejo."""
    filas = db.filas("SELECT clave FROM logros WHERE com_id = ? AND user_id = ? ORDER BY cuando DESC, rowid DESC "
                     "LIMIT ?", (str(com_id), user_id, cantidad))
    return [f["clave"] for f in filas]


def revisar(db, com_id, user_id: str, tema: Tema | None = None) -> list[Logro]:
    """Desbloquea los logros que ya cumple y aún no tenía (con un tema, solo los de esa
    comunidad). Devuelve los nuevos."""
    tiene = conseguidos(db, com_id, user_id)
    nuevos = []
    medidas: dict[str, int] = {}
    for logro in catalogo(tema):
        if logro.clave in tiene:
            continue
        if logro.tipo not in medidas:
            medidas[logro.tipo] = medir(db, com_id, user_id, logro.tipo)
        if medidas[logro.tipo] >= logro.meta_en(tema):
            cursor = db.ejecutar("INSERT OR IGNORE INTO logros (com_id, user_id, clave, cuando) VALUES (?, ?, ?, ?)",
                                 (str(com_id), user_id, logro.clave, db.ahora()))
            if cursor.rowcount == 1:
                nuevos.append(logro)
    return nuevos
