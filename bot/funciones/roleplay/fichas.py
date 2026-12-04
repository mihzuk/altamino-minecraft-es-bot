"""Fichas de rol (!ficha): cada miembro apunta sus personajes con los datos que quiera (raza,
edad, poderes, historia...) y cualquiera puede consultarlos. Viven en la base de datos de
Bigotes, no en AltAmino: los personajes de la app son de cada cuenta y Bigotes no puede crearlos
por otros.
"""

import json
import time
import unicodedata
from dataclasses import dataclass

MAX_FICHAS = 5
MAX_NOMBRE = 40
MAX_CAMPOS = 12
MAX_CAMPO = 20
MAX_VALOR = 300


@dataclass(frozen=True)
class Ficha:
    user_id: str
    nombre: str
    campos: list[tuple[str, str]]


def clave(nombre: str) -> str:
    """El nombre para buscarlo: sin mayúsculas, tildes ni espacios de más."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", nombre.casefold())
                         if unicodedata.category(c) != "Mn")
    return " ".join(sin_tildes.split())


def _ficha(fila) -> Ficha:
    return Ficha(fila["user_id"], fila["nombre"], [(c, v) for c, v in json.loads(fila["campos"])])


def de(db, com_id, user_id: str) -> list[Ficha]:
    """Las fichas de alguien, de la más antigua a la más nueva."""
    return [_ficha(f) for f in db.filas(
        "SELECT * FROM fichas WHERE com_id = ? AND user_id = ? ORDER BY creada, nombre", (str(com_id), user_id))]


def buscar(db, com_id, nombre: str, user_id: str | None = None) -> Ficha | None:
    """La ficha con ese nombre: la tuya si tienes una; si no, la de quien la creó primero."""
    filas = db.filas("SELECT * FROM fichas WHERE com_id = ? AND clave = ? ORDER BY creada",
                     (str(com_id), clave(nombre)))
    propia = next((f for f in filas if f["user_id"] == user_id), None)
    elegida = propia or (filas[0] if filas else None)
    return _ficha(elegida) if elegida else None


def crear(db, com_id, user_id: str, nombre: str) -> str | None:
    """Crea una ficha vacía. Devuelve None si fue bien, o por qué no: «larga», «llenas», «repetida»."""
    nombre = " ".join(nombre.split())
    if not nombre or len(nombre) > MAX_NOMBRE:
        return "larga"
    if len(de(db, com_id, user_id)) >= MAX_FICHAS:
        return "llenas"
    cursor = db.ejecutar(
        "INSERT OR IGNORE INTO fichas (com_id, user_id, clave, nombre, campos, creada) VALUES (?, ?, ?, ?, '[]', ?)",
        (str(com_id), user_id, clave(nombre), nombre, int(time.time())))
    return None if cursor.rowcount else "repetida"


def leer_campos(lineas: list[str]) -> list[tuple[str, str]] | None:
    """«Raza: gato» -> [("Raza", "gato")]. «Raza:» sin nada detrás quita el campo (valor vacío).
    None si alguna línea no tiene los dos puntos."""
    campos = []
    for linea in lineas:
        if not linea.strip():
            continue
        campo, dos_puntos, valor = linea.partition(":")
        if not dos_puntos or not campo.strip():
            return None
        campos.append((" ".join(campo.split())[:MAX_CAMPO], valor.strip()[:MAX_VALOR]))
    return campos


def editar(db, com_id, user_id: str, nombre: str, cambios: list[tuple[str, str]]) -> Ficha | None:
    """Cambia, añade o quita (valor vacío) campos de una ficha tuya, conservando el orden. None si
    no tienes una ficha con ese nombre. Como mucho MAX_CAMPOS campos: los que sobran no entran."""
    fila = db.fila("SELECT * FROM fichas WHERE com_id = ? AND user_id = ? AND clave = ?",
                   (str(com_id), user_id, clave(nombre)))
    if fila is None:
        return None
    campos = _ficha(fila).campos
    for campo, valor in cambios:
        i = next((i for i, (c, _) in enumerate(campos) if clave(c) == clave(campo)), None)
        if i is not None and valor:
            campos[i] = (campos[i][0], valor)
        elif i is not None:
            del campos[i]
        elif valor and len(campos) < MAX_CAMPOS:
            campos.append((campo, valor))
    db.ejecutar("UPDATE fichas SET campos = ? WHERE com_id = ? AND user_id = ? AND clave = ?",
                (json.dumps(campos, ensure_ascii=False), str(com_id), user_id, clave(nombre)))
    return Ficha(user_id, fila["nombre"], campos)


def borrar(db, com_id, user_id: str, nombre: str) -> bool:
    return bool(db.ejecutar("DELETE FROM fichas WHERE com_id = ? AND user_id = ? AND clave = ?",
                            (str(com_id), user_id, clave(nombre))).rowcount)
