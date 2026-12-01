"""Encontrar a alguien por su nick, para que los comandos funcionen sin mencionar: "!perfil Alex"
en vez de "!perfil @Alex" (las menciones son incómodas en el móvil).

Primero se busca entre los miembros que Bigotes ya conoce (rápido, sin preguntar a nadie); si no
está, se pregunta a AltAmino (search_users). Si se encuentra, el mensaje se reescribe como si se
hubiera mencionado a esa persona, así los comandos no cambian.
"""

import logging
import unicodedata

log = logging.getLogger("bot")

#palabras que algunos comandos usan después del nombre del comando y nunca son un nick
#(!perfil texto, !cita borrar 3...)
NO_SON_NICKS = {"texto", "borrar", "quitar", "todo", "todos", "aqui", "aquí", "no"}
#cuántas palabras se prueban como nick (los nicks con espacios: "Alex el Grande")
MAX_PALABRAS = 4


def _normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto.casefold().strip())
    return "".join(c for c in sin_tildes if not unicodedata.combining(c))


def conocidos(db, com_id, nick: str) -> list[tuple[str, str]]:
    """Los miembros que Bigotes ya ha visto con ese nick (sin importar mayúsculas ni tildes),
    del que escribió más recientemente al que menos: (user_id, nick)."""
    buscado = _normalizar(nick)
    filas = db.filas("SELECT user_id, nickname FROM usuarios WHERE com_id = ? AND nickname IS NOT NULL "
                     "AND lower(nickname) = lower(?) ORDER BY ultimo_mensaje DESC", (str(com_id), nick.strip()))
    if filas:
        return [(f["user_id"], f["nickname"]) for f in filas]
    #con tildes o letras raras, lower() de SQLite no basta: se compara aquí
    filas = db.filas("SELECT user_id, nickname FROM usuarios WHERE com_id = ? AND nickname IS NOT NULL "
                     "ORDER BY ultimo_mensaje DESC", (str(com_id),))
    return [(f["user_id"], f["nickname"]) for f in filas if _normalizar(f["nickname"]) == buscado]


async def en_altamino(sub_client, nick: str) -> tuple[str, str] | None:
    """Busca el nick en la comunidad. Solo vale si coincide entero (no "Alexander" por "Alex")."""
    if sub_client is None:
        return None
    try:
        perfiles = await sub_client.search_users(nick, size=10)
    except Exception as error:
        log.warning("No pude buscar a %s en AltAmino: %s", nick, error)
        return None
    buscado = _normalizar(nick)
    for perfil in perfiles:
        if perfil.userId and perfil.nickname and _normalizar(perfil.nickname) == buscado:
            return perfil.userId, perfil.nickname
    return None


async def resolver(db, sub_client, com_id, texto: str) -> tuple[str, str] | None:
    """Si el mensaje "!comando Nick resto..." nombra a alguien sin mencionarle, devuelve el
    mensaje reescrito ("!comando @Nick resto...") y su ID. None si no nombra a nadie conocido."""
    partes = texto.split()
    if len(partes) < 2:
        return None
    args = partes[1:]
    if args[0].lstrip("@").casefold() in NO_SON_NICKS:
        return None
    #primero las combinaciones más largas: "Alex el Grande" antes que "Alex"
    for largo in range(min(MAX_PALABRAS, len(args)), 0, -1):
        nick = " ".join(args[:largo]).lstrip("@")
        if not nick:
            continue
        encontrados = conocidos(db, com_id, nick)
        if encontrados:
            return _reescribir(partes[0], encontrados[0][1], args[largo:]), encontrados[0][0]
    #si no lo conoce, se pregunta a AltAmino por la primera palabra
    encontrado = await en_altamino(sub_client, args[0].lstrip("@"))
    if encontrado is not None:
        return _reescribir(partes[0], encontrado[1], args[1:]), encontrado[0]
    return None


def _reescribir(comando: str, nick: str, resto: list[str]) -> str:
    #el nick va en una sola palabra con @, como una mención: así los comandos lo ignoran al
    #leer el resto (cantidades, nombres de mobs...)
    return " ".join([comando, "@" + nick.replace(" ", "_"), *resto])
