"""Temporadas: cada mes es una temporada. Jugar da puntos (trivia, jefes, mobs nuevos,
misiones, cosechas, cuidar a Bigotes, ganar el reto semanal) y con ellos se van cobrando los
premios del pase. Al acabar el mes, los tres primeros ganan esmeraldas y una insignia, y los
puntos vuelven a cero.

- Cada función que da puntos llama a sumar() con su motivo; los puntos de cada motivo están
  aquí (PUNTOS), así se ajustan sin tocar el resto.
- Los premios del pase se cobran solos al llegar a cada nivel: cobrar_pase() los da y dice
  cuáles, y Bigotes los anuncia como los logros, después de cada mensaje.
- El cierre de la temporada lo hace el vigilante: cerrar_pendientes() reparte el podio de los
  meses que ya terminaron (aunque el bot estuviera apagado ese día).
"""

from dataclasses import dataclass
from datetime import timedelta

from bot.funciones.cuenta import titulos_amino
from bot.nucleo import tiempo

#los puntos que da cada cosa
PUNTOS = {
    "trivia": 5,
    "jefe": 20,
    "mob_nuevo": 3,
    "mision": 5,
    "cosecha": 1,
    "gatito": 2,
    "reto": 50,
    "adivina": 3,
}


@dataclass(frozen=True)
class Nivel:
    puntos: int
    esmeraldas: int = 0
    #algo exclusivo de la TIENDA; si ya lo tiene, se le dan estas esmeraldas en su lugar
    articulo: str | None = None
    en_su_lugar: int = 0


#el pase: los premios que se cobran al llegar a cada número de puntos
PASE = (
    Nivel(100, esmeraldas=200),
    Nivel(300, esmeraldas=500),
    Nivel(600, articulo="fondo_aurora", en_su_lugar=1000),
)
#el podio de cada temporada: esmeraldas para el 1.º, 2.º y 3.º
PODIO = (1000, 600, 300)


def actual() -> str:
    """La temporada de ahora: "2026-12"."""
    return tiempo.hoy().strftime("%Y-%m")


def sumar(db, com_id, user_id: str, nickname: str | None, motivo: str, veces: int = 1) -> int:
    """Suma los puntos de algo que ha hecho. Devuelve los que ha sumado."""
    puntos = PUNTOS[motivo] * veces
    if puntos <= 0:
        return 0
    db.ejecutar(
        "INSERT INTO temporada_puntos (com_id, temporada, user_id, nickname, puntos) VALUES (?, ?, ?, ?, ?) "
        "ON CONFLICT (com_id, temporada, user_id) DO UPDATE SET puntos = puntos + excluded.puntos, "
        "nickname = COALESCE(excluded.nickname, nickname)",
        (str(com_id), actual(), user_id, nickname, puntos))
    return puntos


def puntos(db, com_id, user_id: str, temporada: str | None = None) -> int:
    fila = db.fila("SELECT puntos FROM temporada_puntos WHERE com_id = ? AND temporada = ? AND user_id = ?",
                   (str(com_id), temporada or actual(), user_id))
    return fila["puntos"] if fila else 0


def clasificacion(db, com_id, cantidad: int, temporada: str | None = None) -> list[tuple[str, str | None, int]]:
    """Los que más puntos llevan: (user_id, nick, puntos)."""
    filas = db.filas("SELECT user_id, nickname, puntos FROM temporada_puntos WHERE com_id = ? AND temporada = ? "
                     "AND puntos > 0 ORDER BY puntos DESC, user_id LIMIT ?",
                     (str(com_id), temporada or actual(), cantidad))
    return [(f["user_id"], f["nickname"], f["puntos"]) for f in filas]


def siguiente(puntos_: int) -> Nivel | None:
    """El próximo premio del pase al que aún no ha llegado."""
    return next((nivel for nivel in PASE if puntos_ < nivel.puntos), None)


@dataclass(frozen=True)
class Cobro:
    nivel: Nivel
    esmeraldas: int
    #el artículo exclusivo que se ha llevado (None si eran esmeraldas)
    articulo: str | None


def cobrar_pase(db, com_id, user_id: str, nickname: str | None) -> list[Cobro]:
    """Da los premios del pase a los que acaba de llegar (cada uno, una sola vez por temporada)."""
    fila = db.fila("SELECT puntos, cobrado FROM temporada_puntos WHERE com_id = ? AND temporada = ? AND user_id = ?",
                   (str(com_id), actual(), user_id))
    if fila is None:
        return []
    alcanzados = sum(1 for nivel in PASE if fila["puntos"] >= nivel.puntos)
    if alcanzados <= fila["cobrado"]:
        return []
    #se marca primero, así dos mensajes seguidos no cobran dos veces
    cursor = db.ejecutar("UPDATE temporada_puntos SET cobrado = ? WHERE com_id = ? AND temporada = ? AND user_id = ? "
                         "AND cobrado = ?", (alcanzados, str(com_id), actual(), user_id, fila["cobrado"]))
    if cursor.rowcount != 1:
        return []
    cobros = []
    for nivel in PASE[fila["cobrado"]:alcanzados]:
        articulo, esmeraldas = None, nivel.esmeraldas
        if nivel.articulo:
            nuevo = db.ejecutar("INSERT OR IGNORE INTO compras (com_id, user_id, articulo) VALUES (?, ?, ?)",
                                (str(com_id), user_id, nivel.articulo)).rowcount
            articulo, esmeraldas = (nivel.articulo, 0) if nuevo else (None, nivel.en_su_lugar)
        if esmeraldas:
            db.pagar_esmeraldas(com_id, user_id, nickname, esmeraldas)
        cobros.append(Cobro(nivel, esmeraldas, articulo))
    return cobros


@dataclass(frozen=True)
class Cierre:
    com_id: str
    temporada: str
    #(user_id, nick, puntos, esmeraldas) de los tres primeros
    podio: list[tuple[str, str | None, int, int]]


def cerrar_pendientes(db) -> list[Cierre]:
    """Cierra las temporadas ya terminadas que aún no tienen podio y reparte sus premios."""
    ahora = actual()
    pendientes = db.filas(
        "SELECT DISTINCT com_id, temporada FROM temporada_puntos p WHERE temporada < ? AND NOT EXISTS "
        "(SELECT 1 FROM temporada_podio c WHERE c.com_id = p.com_id AND c.temporada = p.temporada)", (ahora,))
    cierres = []
    for fila in pendientes:
        com_id, temporada = fila["com_id"], fila["temporada"]
        podio = []
        for puesto, (user_id, nick, puntos_) in enumerate(clasificacion(db, com_id, len(PODIO), temporada), start=1):
            premio = PODIO[puesto - 1]
            db.ejecutar("INSERT INTO temporada_podio (com_id, temporada, puesto, user_id, nickname, puntos) "
                        "VALUES (?, ?, ?, ?, ?, ?)", (com_id, temporada, puesto, user_id, nick, puntos_))
            db.pagar_esmeraldas(com_id, user_id, nick, premio)
            if puesto == 1:
                titulos_amino.pedir(db, com_id, user_id, titulos_amino.campeon(nombre(temporada)))
            podio.append((user_id, nick, puntos_, premio))
        if not podio:
            #nadie tuvo puntos: se apunta igual como cerrada
            db.ejecutar("INSERT INTO temporada_podio (com_id, temporada, puesto) VALUES (?, ?, 0)", (com_id, temporada))
        cierres.append(Cierre(com_id, temporada, podio))
    return cierres


def nombre(temporada: str) -> str:
    """ "2026-12" -> "diciembre de 2026" """
    anio, mes = temporada.split("-")
    meses = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
             "noviembre", "diciembre")
    return f"{meses[int(mes) - 1]} de {anio}"


def dias_que_quedan() -> int:
    hoy = tiempo.hoy()
    #el día 28 + 4 días siempre cae en el mes siguiente
    siguiente_mes = (hoy.replace(day=28) + timedelta(days=4)).replace(day=1)
    return (siguiente_mes - hoy).days
