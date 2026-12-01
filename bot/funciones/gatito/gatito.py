"""Bigotes como mascota de la comunidad (un Tamagotchi): tiene comida, ánimo y pelo, que bajan
con las horas, y los miembros le cuidan con !alimentar (con un pescado), !jugar y !cepillar.

- Cada cosa va de 0 a 100. No hace falta ninguna tarea en segundo plano: se guarda el valor y
  cuándo, y lo que ha bajado desde entonces se calcula al leerlo.
- Cada persona puede hacer cada cuidado una vez cada ESPERA, y gana unas esmeraldas.
- Si Bigotes está feliz, el !diario de todos da un poco más (BONO_DIARIO).
"""

from dataclasses import dataclass

from bot.funciones.temporada import temporada

#lo que baja cada hora
BAJA_POR_HORA = {"comida": 4.0, "animo": 3.0, "pelo": 2.0}
#lo que sube cada cuidado, y qué cuida cada uno
CUIDADOS = {"alimentar": ("comida", 30), "jugar": ("animo", 25), "cepillar": ("pelo", 35)}
#lo que se come al alimentarle (uno de estos, del inventario; el primero que tenga)
PESCADOS = ("bacalao", "salmon", "pez_tropical")
#segundos entre dos veces del mismo cuidado de la misma persona, y lo que gana
ESPERA = 2 * 3600
PREMIO = 5
#con qué media está feliz, y cuánto más da el !diario entonces (en %)
FELIZ = 70
TRISTE = 35
BONO_DIARIO = 20
#un gato recién llegado está normal: para que esté feliz hay que cuidarle
INICIAL = 60.0


@dataclass(frozen=True)
class Estado:
    comida: float
    animo: float
    pelo: float

    @property
    def media(self) -> float:
        return (self.comida + self.animo + self.pelo) / 3

    @property
    def humor(self) -> str:
        """feliz, normal, triste o hambriento (el hambre va antes que todo)."""
        if self.comida < 25:
            return "hambriento"
        if self.media >= FELIZ:
            return "feliz"
        if self.media < TRISTE:
            return "triste"
        return "normal"

    @property
    def feliz(self) -> bool:
        return self.humor == "feliz"


def _leer(db, com_id) -> tuple[Estado, int]:
    fila = db.fila("SELECT comida, animo, pelo, cuando FROM gatito WHERE com_id = ?", (str(com_id),))
    if fila is None:
        #la primera vez que se le mira, llega a la comunidad: desde ahí empieza a cansarse
        inicial = Estado(INICIAL, INICIAL, INICIAL)
        _guardar(db, com_id, inicial)
        return inicial, db.ahora()
    return Estado(fila["comida"], fila["animo"], fila["pelo"]), fila["cuando"]


def estado(db, com_id) -> Estado:
    """Cómo está ahora, con lo que ha bajado desde la última vez."""
    guardado, cuando = _leer(db, com_id)
    horas = max(0, db.ahora() - cuando) / 3600
    return Estado(*(max(0.0, getattr(guardado, cosa) - BAJA_POR_HORA[cosa] * horas)
                    for cosa in ("comida", "animo", "pelo")))


def _guardar(db, com_id, nuevo: Estado) -> None:
    db.ejecutar("INSERT INTO gatito (com_id, comida, animo, pelo, cuando) VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT (com_id) DO UPDATE SET comida = excluded.comida, animo = excluded.animo, "
                "pelo = excluded.pelo, cuando = excluded.cuando",
                (str(com_id), nuevo.comida, nuevo.animo, nuevo.pelo, db.ahora()))


@dataclass(frozen=True)
class Cuidado:
    antes: Estado
    despues: Estado
    #el pescado que se ha comido (solo al alimentarle)
    pescado: str | None
    premio: int


@dataclass(frozen=True)
class Espera:
    segundos: int


def cuidar(db, com_id, user_id: str, nickname: str | None, cuidado: str) -> Cuidado | Espera | None:
    """Hace un cuidado. Devuelve Espera si aún no le toca a esa persona, o None si para
    alimentarle no tiene pescado."""
    accion = f"gatito_{cuidado}"
    ahora = db.ahora()
    hasta = db.espera(com_id, user_id, accion)
    if hasta > ahora:
        return Espera(hasta - ahora)
    pescado = None
    if cuidado == "alimentar":
        inventario = db.inventario(com_id, user_id)
        pescado = next((p for p in PESCADOS if inventario.get(p, 0) > 0), None)
        if pescado is None or not db.gastar_material(com_id, user_id, pescado):
            return None
    antes = estado(db, com_id)
    cosa, sube = CUIDADOS[cuidado]
    valores = {c: getattr(antes, c) for c in ("comida", "animo", "pelo")}
    valores[cosa] = min(100.0, valores[cosa] + sube)
    despues = Estado(**valores)
    _guardar(db, com_id, despues)
    db.poner_espera(com_id, user_id, accion, ahora + ESPERA)
    db.pagar_esmeraldas(com_id, user_id, nickname, PREMIO)
    temporada.sumar(db, com_id, user_id, nickname, "gatito")
    db.ejecutar("INSERT INTO gatito_cuidados (com_id, user_id, veces) VALUES (?, ?, 1) "
                "ON CONFLICT (com_id, user_id) DO UPDATE SET veces = veces + 1", (str(com_id), user_id))
    return Cuidado(antes, despues, pescado, PREMIO)


def bono_diario(db, com_id, esmeraldas: int) -> int:
    """Las esmeraldas de más que da el !diario si Bigotes está feliz (0 si no)."""
    return round(esmeraldas * BONO_DIARIO / 100) if estado(db, com_id).feliz else 0


def cuidadores(db, com_id, cantidad: int) -> list[tuple[str, str | None, int]]:
    """Los que más le han cuidado: (user_id, nick, veces)."""
    filas = db.filas("SELECT g.user_id, u.nickname, g.veces FROM gatito_cuidados g LEFT JOIN usuarios u "
                     "ON u.com_id = g.com_id AND u.user_id = g.user_id WHERE g.com_id = ? "
                     "ORDER BY g.veces DESC LIMIT ?", (str(com_id), cantidad))
    return [(f["user_id"], f["nickname"], f["veces"]) for f in filas]
