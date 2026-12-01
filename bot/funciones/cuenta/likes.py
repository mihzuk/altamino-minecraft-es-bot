"""Bigotes da "me gusta" a los blogs nuevos de la comunidad, como haría un miembro que los lee.

Anima a quien publica, sobre todo a la gente nueva. El vigilante mira cada pocos minutos las
publicaciones recientes; a las que no había visto (y no tienen ya su like) les da uno.

- La primera vez que mira una comunidad solo apunta lo que hay, para no ponerse a dar like a
  todo lo antiguo de golpe.
- Como mucho MAX_POR_VUELTA por vuelta, y nunca a sus propias publicaciones.
- Viene apagado: se enciende con !config likes-blogs si.

Comprobado en vivo el 2026-12-01: el like sube el contador del blog y se puede quitar.
"""

#cuántas publicaciones recientes se miran y a cuántas, como mucho, se da like en cada vuelta
CANTIDAD = 25
MAX_POR_VUELTA = 5
#votedValue de AltAmino: 4 si la cuenta ya le ha dado like
YA_TIENE_LIKE = 4


def a_cuales_dar_like(db, com_id, blogs: list[dict], bot_id: str | None) -> list[str]:
    """De las publicaciones recientes (de la más nueva a la más antigua), a cuáles dar like: de
    la más antigua a la más nueva. Todas quedan apuntadas como vistas."""
    ids = [b["blogId"] for b in blogs if b.get("blogId")]
    if not ids:
        return []
    primera_vez = db.fila("SELECT 1 FROM blogs_vistos WHERE com_id = ? LIMIT 1", (str(com_id),)) is None
    marcas = ",".join("?" * len(ids))
    vistos = {f["blog_id"] for f in db.filas(
        f"SELECT blog_id FROM blogs_vistos WHERE com_id = ? AND blog_id IN ({marcas})", (str(com_id), *ids))}
    ahora = db.ahora()
    for blog_id in ids:
        if blog_id not in vistos:
            db.ejecutar("INSERT OR IGNORE INTO blogs_vistos (com_id, blog_id, visto) VALUES (?, ?, ?)",
                        (str(com_id), blog_id, ahora))
    if primera_vez:
        return []
    nuevos = [b["blogId"] for b in reversed(blogs)
              if b.get("blogId") and b["blogId"] not in vistos
              and (b.get("author") or {}).get("uid") != bot_id
              and b.get("votedValue") != YA_TIENE_LIKE]
    return nuevos[-MAX_POR_VUELTA:]


def fue_bien(respuesta: dict) -> bool:
    return (respuesta or {}).get("api:statuscode", 0) == 0
