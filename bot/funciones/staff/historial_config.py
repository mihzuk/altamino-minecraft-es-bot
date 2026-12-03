"""El historial de !config: quién cambió qué ajuste y cuándo, por comunidad.

Se guarda en la tabla de ajustes (con una clave que no empieza por "config:", así no se confunde
con un ajuste) como una lista JSON con los últimos MAXIMO cambios.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

CLAVE = "historial-config:"
#cuántos cambios se recuerdan por comunidad
MAXIMO = 30


@dataclass(frozen=True)
class Cambio:
    cuando: int
    uid: str
    nick: str | None
    clave: str
    antes: str | None
    despues: str | None


def _leer(db, com_id) -> list[dict]:
    try:
        datos = json.loads(db.ajuste(f"{CLAVE}{com_id}") or "[]")
    except ValueError:
        return []
    return datos if isinstance(datos, list) else []


def apuntar(db, com_id, uid: str, nick: str | None, clave: str, antes: str | None, despues: str | None,
            cuando: float | None = None) -> None:
    """Apunta un cambio (si el valor no cambió, no se apunta nada)."""
    if antes == despues:
        return
    lista = _leer(db, com_id)
    lista.append({"cuando": int(cuando if cuando is not None else time.time()), "uid": uid, "nick": nick,
                  "clave": clave, "antes": antes, "despues": despues})
    db.guardar_ajuste(f"{CLAVE}{com_id}", json.dumps(lista[-MAXIMO:], ensure_ascii=False))


def ultimos(db, com_id, cuantos: int = 10) -> list[Cambio]:
    """Los últimos cambios, del más reciente al más antiguo."""
    cambios = []
    for dato in reversed(_leer(db, com_id)):
        try:
            cambios.append(Cambio(int(dato["cuando"]), str(dato["uid"]), dato.get("nick"), str(dato["clave"]),
                                  dato.get("antes"), dato.get("despues")))
        except (KeyError, TypeError, ValueError):
            continue
        if len(cambios) >= cuantos:
            break
    return cambios
