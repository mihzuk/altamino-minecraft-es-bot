"""Respuestas en el muro de Bigotes: cada pocos minutos mira los comentarios nuevos de su perfil
y contesta a cada uno (la respuesta queda colgada del comentario).

La primera vez solo apunta los que ya había, para no contestar comentarios viejos. Las frases
están en el muro.json de cada tema.
"""

import random

from bot import datos
from bot.dibujo.estilo import GATO
from bot.nucleo.aleatorio import generador

#como mucho tantas respuestas por vuelta
MAX_POR_VUELTA = 5


def respuesta(nombre: str, azar: random.Random | None = None, carpeta: str | None = None) -> str:
    """Una de las frases (las del tema de la comunidad), centrada y en cursiva, con el gatito
    debajo (el formato de Amino también se ve en los comentarios del muro)."""
    frase = generador(azar).choice(datos.cargar("muro", carpeta)["respuestas"]).format(nombre=nombre)
    return f"[CI]{frase}\n[C]{GATO}"


def _vistos(db, com_id, ids: list[str]) -> set[str]:
    if not ids:
        return set()
    marcas = ",".join("?" * len(ids))
    filas = db.filas(f"SELECT comment_id FROM muro_vistos WHERE com_id = ? AND comment_id IN ({marcas})",
                     (str(com_id), *ids))
    return {f["comment_id"] for f in filas}


def a_cuales_contestar(db, com_id, comentarios: list[dict], bot_id: str | None) -> list[dict]:
    """De los comentarios del muro (del más nuevo al más antiguo), los que hay que contestar, del
    más antiguo al más nuevo. Todos quedan apuntados como vistos."""
    primera_vez = db.fila("SELECT 1 FROM muro_vistos WHERE com_id = ? LIMIT 1", (str(com_id),)) is None
    ids = [c["commentId"] for c in comentarios if c.get("commentId")]
    ya_vistos = _vistos(db, com_id, ids)
    for comment_id in ids:
        db.ejecutar("INSERT OR IGNORE INTO muro_vistos (com_id, comment_id, visto) VALUES (?, ?, ?)",
                    (str(com_id), comment_id, db.ahora()))
    if primera_vez:
        return []
    nuevos = [c for c in reversed(comentarios)
              if c.get("commentId") and c["commentId"] not in ya_vistos
              and (c.get("author") or {}).get("uid") != bot_id]
    return nuevos[-MAX_POR_VUELTA:]
