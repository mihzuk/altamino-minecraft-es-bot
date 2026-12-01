"""Bigotes sigue a los miembros de la comunidad, como haría una persona desde la app.

AltAmino no avisa de quién entra, así que el vigilante, cada pocos minutos:
- mira los miembros más recientes y sigue a los que aún no sigue (los que acaban de entrar);
- recorre poco a poco el resto de la lista (del más nuevo al más antiguo) hasta haber pasado
  por todos. Por dónde va se guarda, así un reinicio no lo hace empezar de cero.

Va despacio a propósito: uno por uno (AltAmino no tiene la de seguir a varios de golpe), con
una pausa, y pocos por vuelta, para no parecer spam.
A quien ya se ha seguido (o se intentó y falló) se le apunta y no se le vuelve a pedir.
"""

#cuántos miembros recientes se miran en cada vuelta (los que acaban de entrar)
RECIENTES = 25
#cuántos miembros antiguos se repasan en cada vuelta, hasta haber pasado por todos
POR_VUELTA = 10
#el recorrido de los antiguos: por qué posición de la lista va, o FIN si ya pasó por todos
CLAVE_CURSOR = "seguir_cursor:"
FIN = "fin"
#followingStatus de AltAmino en un perfil: 1 si Bigotes ya lo sigue
YA_LO_SIGUE = 1


def cursor(db, com_id) -> int | None:
    """Por qué posición va el recorrido de los antiguos, o None si ya terminó."""
    valor = db.ajuste(CLAVE_CURSOR + str(com_id))
    if valor == FIN:
        return None
    try:
        return int(valor or 0)
    except ValueError:
        return 0


def avanzar(db, com_id, cuantos_habia: int) -> None:
    """Tras repasar una página de antiguos: la siguiente, o FIN si ya no quedaban."""
    actual = cursor(db, com_id)
    if actual is None:
        return
    valor = FIN if cuantos_habia == 0 else str(actual + cuantos_habia)
    db.guardar_ajuste(CLAVE_CURSOR + str(com_id), valor)


def a_quien_seguir(db, com_id, perfiles: list[dict], bot_id: str | None) -> list[str]:
    """De una lista de perfiles, los IDs que aún no sigue (sin repetir y sin el propio Bigotes).
    Los que AltAmino dice que ya sigue quedan apuntados sin pedir nada."""
    candidatos: list[str] = []
    ya_seguidos: list[str] = []
    for perfil in perfiles:
        uid = perfil.get("uid")
        if not uid or uid == bot_id or uid in candidatos:
            continue
        if perfil.get("followingStatus") == YA_LO_SIGUE:
            ya_seguidos.append(uid)
        else:
            candidatos.append(uid)
    apuntar(db, com_id, ya_seguidos)
    if not candidatos:
        return []
    marcas = ",".join("?" * len(candidatos))
    apuntados = {f["user_id"] for f in db.filas(
        f"SELECT user_id FROM seguidos WHERE com_id = ? AND user_id IN ({marcas})", (str(com_id), *candidatos))}
    return [uid for uid in candidatos if uid not in apuntados]


def apuntar(db, com_id, user_ids: list[str], bien: bool = True) -> None:
    """Apunta que ya se pidió seguir a esas personas (bien: si AltAmino lo aceptó)."""
    ahora = db.ahora()
    for uid in user_ids:
        db.ejecutar("INSERT OR IGNORE INTO seguidos (com_id, user_id, cuando, bien) VALUES (?, ?, ?, ?)",
                    (str(com_id), uid, ahora, int(bien)))


def cuantos(db, com_id) -> int:
    """A cuántos sigue ya en esa comunidad."""
    fila = db.fila("SELECT COUNT(*) AS n FROM seguidos WHERE com_id = ? AND bien = 1", (str(com_id),))
    return fila["n"] if fila else 0


def fue_bien(respuesta: dict) -> bool:
    return (respuesta or {}).get("api:statuscode", 0) == 0


def no_existe(error: Exception) -> bool:
    """Si AltAmino contesta que esa función no la tiene (no vale la pena seguir probando)."""
    return "does not exist" in str(error).lower()
