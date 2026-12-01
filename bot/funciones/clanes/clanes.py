"""Clanes (aldeas): grupos de miembros con un nombre, un jefe y un banco común.

- Crear uno cuesta PRECIO. Cada miembro puede estar en un clan como mucho.
- El banco solo sube (con !clan donar) y no se puede sacar: así no sirve para mover
  esmeraldas de una cuenta a otra. Lo que hay en el banco da el nivel, y el nivel, las plazas.
- Los clanes compiten con los puntos de temporada de sus miembros. Al cerrar cada temporada, los
  miembros del mejor clan ganan PREMIO_MEJOR cada uno (lo llama el vigilante, tras el podio).
- El jefe invita (la otra persona contesta con !aceptar o !rechazar) y puede expulsar. Si el
  jefe se va, el clan pasa a quien más ha donado; si no queda nadie, el clan desaparece.
"""

from dataclasses import dataclass

from bot.funciones.temporada import temporada

PRECIO = 1000
LARGO_NOMBRE = (3, 20)
#lo que hay que tener en el banco para cada nivel (el 1 es al crearlo)
NIVELES = (0, 2000, 5000, 10000, 25000)
#plazas: las de base más una por nivel
PLAZAS_BASE = 5
DURACION_INVITACION = 300
PREMIO_MEJOR = 300


@dataclass(frozen=True)
class Clan:
    id: int
    com_id: str
    nombre: str
    lider_id: str
    banco: int

    @property
    def nivel(self) -> int:
        return sum(1 for minimo in NIVELES if self.banco >= minimo)

    @property
    def plazas(self) -> int:
        return PLAZAS_BASE + self.nivel

    @property
    def para_subir(self) -> int | None:
        """Lo que falta en el banco para el siguiente nivel (None si ya está en el último)."""
        return NIVELES[self.nivel] - self.banco if self.nivel < len(NIVELES) else None


@dataclass(frozen=True)
class Miembro:
    user_id: str
    nickname: str | None
    donado: int


def _clan(fila) -> Clan:
    return Clan(fila["id"], fila["com_id"], fila["nombre"], fila["lider_id"], fila["banco"])


def _clan_o_nada(fila) -> Clan | None:
    return _clan(fila) if fila else None


def obtener(db, clan_id: int) -> Clan | None:
    return _clan_o_nada(db.fila("SELECT * FROM clanes WHERE id = ?", (clan_id,)))


def de(db, com_id, user_id: str) -> Clan | None:
    """El clan de alguien, si tiene."""
    return _clan_o_nada(db.fila("SELECT c.* FROM clanes c JOIN clan_miembros m ON m.clan_id = c.id "
                         "WHERE m.com_id = ? AND m.user_id = ?", (str(com_id), user_id)))


def buscar(db, com_id, nombre: str) -> Clan | None:
    return _clan_o_nada(db.fila("SELECT * FROM clanes WHERE com_id = ? AND nombre = ? COLLATE NOCASE",
                         (str(com_id), nombre.strip())))


def miembros(db, clan: Clan) -> list[Miembro]:
    filas = db.filas("SELECT user_id, nickname, donado FROM clan_miembros WHERE clan_id = ? "
                     "ORDER BY donado DESC, desde", (clan.id,))
    return [Miembro(f["user_id"], f["nickname"], f["donado"]) for f in filas]


def _entrar(con, clan: Clan, user_id: str, nickname: str | None, ahora: int) -> None:
    con.execute("INSERT INTO clan_miembros (com_id, user_id, clan_id, nickname, desde) VALUES (?, ?, ?, ?, ?)",
                (clan.com_id, user_id, clan.id, nickname, ahora))


# ---------- crear, entrar y salir ----------

def crear(db, com_id, user_id: str, nickname: str | None, nombre: str) -> Clan | str:
    """Crea un clan con su fundador de jefe. Si no se puede, dice por qué: "nombre", "repetido",
    "ya_tiene" o "pobre"."""
    nombre = " ".join(nombre.split())
    if not LARGO_NOMBRE[0] <= len(nombre) <= LARGO_NOMBRE[1]:
        return "nombre"
    if de(db, com_id, user_id) is not None:
        return "ya_tiene"
    if buscar(db, com_id, nombre) is not None:
        return "repetido"
    if not db.cobrar_esmeraldas(com_id, user_id, PRECIO):
        return "pobre"
    ahora = db.ahora()
    with db.transaccion() as con:
        cursor = con.execute("INSERT INTO clanes (com_id, nombre, lider_id, creado) VALUES (?, ?, ?, ?)",
                             (str(com_id), nombre, user_id, ahora))
        clan = Clan(cursor.lastrowid, str(com_id), nombre, user_id, 0)
        _entrar(con, clan, user_id, nickname, ahora)
    return clan


def invitar(db, clan: Clan, para_id: str) -> str | None:
    """Deja una invitación esperando respuesta. None si va bien; si no: "ya_tiene" o "lleno"."""
    if de(db, clan.com_id, para_id) is not None:
        return "ya_tiene"
    if len(miembros(db, clan)) >= clan.plazas:
        return "lleno"
    db.ejecutar("INSERT INTO clan_invitaciones (com_id, para_id, clan_id, caduca) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (com_id, para_id) DO UPDATE SET clan_id = excluded.clan_id, caduca = excluded.caduca",
                (clan.com_id, para_id, clan.id, db.ahora() + DURACION_INVITACION))
    return None


def quitar_invitacion(db, com_id, para_id: str) -> Clan | None:
    """La invitación que ha recibido alguien (si sigue en plazo), y la quita de la lista."""
    fila = db.fila("SELECT clan_id, caduca FROM clan_invitaciones WHERE com_id = ? AND para_id = ?",
                   (str(com_id), para_id))
    if fila is None:
        return None
    db.ejecutar("DELETE FROM clan_invitaciones WHERE com_id = ? AND para_id = ?", (str(com_id), para_id))
    return obtener(db, fila["clan_id"]) if fila["caduca"] > db.ahora() else None


def unirse(db, clan: Clan, user_id: str, nickname: str | None) -> str | None:
    """Entra en el clan (al aceptar una invitación). None si va bien; si no: "ya_tiene" o "lleno"."""
    if de(db, clan.com_id, user_id) is not None:
        return "ya_tiene"
    if len(miembros(db, clan)) >= clan.plazas:
        return "lleno"
    with db.transaccion() as con:
        _entrar(con, clan, user_id, nickname, db.ahora())
    return None


@dataclass(frozen=True)
class Salida:
    clan: Clan
    #el nuevo jefe, si el que se va lo era y queda alguien; disuelto si no queda nadie
    nuevo_lider: Miembro | None = None
    disuelto: bool = False


def salir(db, com_id, user_id: str) -> Salida | None:
    """Se va de su clan. None si no tenía."""
    clan = de(db, com_id, user_id)
    if clan is None:
        return None
    db.ejecutar("DELETE FROM clan_miembros WHERE com_id = ? AND user_id = ?", (str(com_id), user_id))
    quedan = miembros(db, clan)
    if not quedan:
        db.ejecutar("DELETE FROM clan_invitaciones WHERE clan_id = ?", (clan.id,))
        db.ejecutar("DELETE FROM clanes WHERE id = ?", (clan.id,))
        return Salida(clan, disuelto=True)
    if clan.lider_id != user_id:
        return Salida(clan)
    #el clan pasa a quien más ha donado (y, si empatan, al que lleva más tiempo)
    nuevo = quedan[0]
    db.ejecutar("UPDATE clanes SET lider_id = ? WHERE id = ?", (nuevo.user_id, clan.id))
    return Salida(clan, nuevo_lider=nuevo)


def expulsar(db, clan: Clan, user_id: str) -> bool:
    """El jefe echa a alguien de su clan (no a sí mismo). False si no era de este clan."""
    if user_id == clan.lider_id:
        return False
    cursor = db.ejecutar("DELETE FROM clan_miembros WHERE clan_id = ? AND user_id = ?", (clan.id, user_id))
    return cursor.rowcount == 1


def donar(db, com_id, user_id: str, cantidad: int) -> Clan | None:
    """Pone esmeraldas en el banco de su clan. None si no tiene clan o no le llegan."""
    clan = de(db, com_id, user_id)
    if clan is None or cantidad <= 0 or not db.cobrar_esmeraldas(com_id, user_id, cantidad):
        return None
    with db.transaccion() as con:
        con.execute("UPDATE clanes SET banco = banco + ? WHERE id = ?", (cantidad, clan.id))
        con.execute("UPDATE clan_miembros SET donado = donado + ? WHERE com_id = ? AND user_id = ?",
                    (cantidad, str(com_id), user_id))
    return obtener(db, clan.id)


# ---------- la competición ----------

def clasificacion(db, com_id, temporada_: str | None = None, cantidad: int = 10) -> list[tuple[Clan, int]]:
    """Los clanes por los puntos de temporada de sus miembros de ahora, de más a menos."""
    filas = db.filas(
        "SELECT c.*, COALESCE(SUM(p.puntos), 0) AS total FROM clanes c "
        "JOIN clan_miembros m ON m.clan_id = c.id "
        "LEFT JOIN temporada_puntos p ON p.com_id = m.com_id AND p.user_id = m.user_id AND p.temporada = ? "
        "WHERE c.com_id = ? GROUP BY c.id ORDER BY total DESC, c.creado LIMIT ?",
        (temporada_ or temporada.actual(), str(com_id), cantidad))
    return [(_clan(f), f["total"]) for f in filas]


def premiar_temporada(db, com_id, temporada_: str) -> tuple[Clan, list[Miembro]] | None:
    """Al cerrar una temporada: los miembros del mejor clan ganan PREMIO_MEJOR cada uno (una sola
    vez por temporada). Devuelve el clan y sus miembros, o None si no hay ganador."""
    clasif = clasificacion(db, com_id, temporada_, 1)
    if not clasif or clasif[0][1] <= 0:
        return None
    clan = clasif[0][0]
    cursor = db.ejecutar("INSERT OR IGNORE INTO clan_ganadores (com_id, temporada, clan_id, nombre) VALUES (?, ?, ?, ?)",
                         (str(com_id), temporada_, clan.id, clan.nombre))
    if cursor.rowcount != 1:
        return None
    quienes = miembros(db, clan)
    for miembro in quienes:
        db.pagar_esmeraldas(com_id, miembro.user_id, miembro.nickname, PREMIO_MEJOR)
    return clan, quienes
