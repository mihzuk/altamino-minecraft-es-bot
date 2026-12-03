"""Colección de mobs: con !explorar se encuentran mobs de distintas rarezas que se guardan en la
colección de cada uno. Los repetidos se liberan por esmeraldas o se cambian con otros miembros.

El catálogo (nombre, rareza, lugar, dato curioso y dibujo de cada mob) está en
bot/datos/temas/minecraft/mobs.json. Los números (probabilidades, esperas, precios) están aquí arriba, para
ajustarlos sin tocar la lógica.

La exploración gratis es cada ESPERA_GRATIS; si no quieres esperar, se paga. Lo que se gana de
media liberando un mob (unas 24 esmeraldas) es menos que una exploración pagada, así que la
colección quita esmeraldas de la economía en vez de crear más.
"""

import random
import unicodedata
from dataclasses import dataclass
from enum import Enum
from functools import cache

from bot import datos
from bot.funciones.cuenta import titulos_amino
from bot.funciones.temporada import temporada
from bot.nucleo.aleatorio import generador

# ---------- los números ----------


@dataclass(frozen=True)
class Rareza:
    nombre: str
    #probabilidad de que salga un mob de esta rareza, en %
    probabilidad: float
    #esmeraldas que da liberar uno repetido
    valor: int


RAREZAS = {
    "comun": Rareza("Común", 60, 5),
    "poco_comun": Rareza("Poco común", 25, 15),
    "raro": Rareza("Raro", 11, 50),
    "epico": Rareza("Épico", 3.5, 200),
    "legendario": Rareza("Legendario", 0.5, 1000),
}
#de menos a más rara
ORDEN = tuple(RAREZAS)

#cualquier mob puede salir brillante (no se libera, luce en el álbum)
PROB_BRILLANTE = 0.01
#segundos entre exploraciones gratis
ESPERA_GRATIS = 3 * 3600
#lo que cuesta explorar sin esperar, y cuántas veces al día como mucho
PRECIO_EXPLORAR = 60
MAX_PAGADAS_AL_DIA = 10
#segundos que tiene la otra persona para aceptar un intercambio
DURACION_INTERCAMBIO = 120

#lo que se gana al completar la colección (claves de la TIENDA, exclusivas)
PREMIOS_COMPLETA = ("coleccionista", "marco_coleccionista")

#dónde vive cada mob: el paisaje de su tarjeta (bot/dibujo/escenas.py) y cómo se dice
LUGARES = {
    "llanura": "la llanura", "cerezos": "un bosque de cerezos", "desierto": "el desierto",
    "tundra": "la tundra nevada", "oceano": "el océano", "cueva": "una cueva",
    "nether": "el Nether", "end": "el End", "green_hill": "Green Hill", "espacio": "el espacio",
    "crisis_city": "Crisis City",
}


# ---------- el catálogo ----------

@dataclass(frozen=True)
class Mob:
    clave: str
    nombre: str
    rareza: str
    lugar: str
    dato: str
    #el dibujo de su cara: 8 filas de letras, y el color de cada letra ("." es transparente)
    dibujo: tuple[str, ...]
    colores: tuple[tuple[str, tuple[int, int, int]], ...]
    #el tema de donde sale (bot/datos/temas/<tema>/mobs.json)
    tema: str = datos.TEMA_BASE

    @property
    def icono(self) -> tuple[list[str], dict]:
        """El dibujo en el formato de bot/dibujo/iconos.py."""
        return list(self.dibujo), dict(self.colores)


def _color(hexadecimal: str) -> tuple[int, int, int]:
    rojo, verde, azul = (int(hexadecimal[i:i + 2], 16) for i in (1, 3, 5))
    return rojo, verde, azul


@cache
def catalogo() -> dict[str, Mob]:
    """Los mobs de todos los temas que traen mobs.json, por su clave (única entre todos), en el
    orden de cada archivo (de comunes a legendarios). Lo que ya tiene alguien se busca por la
    clave; el tema importa al explorar, en el álbum y para completar la colección."""
    mobs = {}
    for tema in datos.temas():
        if not datos.tiene(tema, "mobs.json"):
            continue
        for m in datos.cargar("mobs", tema)["mobs"]:
            colores = tuple((letra, _color(valor)) for letra, valor in m["colores"].items())
            mobs[m["clave"]] = Mob(m["clave"], m["nombre"], m["rareza"], m["lugar"], m["dato"],
                                   tuple(m["dibujo"]), colores, tema)
    return mobs


def de_tema(carpeta: str | None = None) -> dict[str, Mob]:
    """Los mobs (o personajes) de la colección de un tema (sin tema, los de siempre)."""
    tema = carpeta or datos.TEMA_BASE
    return {clave: mob for clave, mob in catalogo().items() if mob.tema == tema}


def total(carpeta: str | None = None) -> int:
    return len(de_tema(carpeta))


def normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto.lower().strip())
    return "".join(c for c in sin_tildes if not unicodedata.combining(c)).replace(" ", "_")


def buscar(texto: str, carpeta: str | None = None) -> Mob | None:
    """Un mob del tema por su nombre o su clave, sin importar tildes, mayúsculas ni plurales
    sencillos."""
    buscado = normalizar(texto)
    for mob in de_tema(carpeta).values():
        nombre = normalizar(mob.nombre)
        if buscado in (mob.clave, nombre, nombre + "s", nombre + "es"):
            return mob
    return None


def tirar(azar: random.Random | None = None, minima: str | None = None,
          carpeta: str | None = None) -> tuple[Mob, bool]:
    """Un mob del tema al azar según las rarezas, y si sale brillante. minima: la rareza más
    baja que puede salir (por ejemplo, "epico" como premio)."""
    azar = generador(azar)
    mobs = de_tema(carpeta).values()
    desde = ORDEN.index(minima) if minima else 0
    #solo las rarezas que tiene el tema
    rarezas = [r for r in ORDEN[desde:] if any(m.rareza == r for m in mobs)]
    rareza = azar.choices(rarezas, weights=[RAREZAS[r].probabilidad for r in rarezas])[0]
    mob = azar.choice([m for m in mobs if m.rareza == rareza])
    return mob, azar.random() < PROB_BRILLANTE


def tirar_de(lugar: str, azar: random.Random | None = None, carpeta: str | None = None) -> tuple[Mob, bool]:
    """Un mob del tema de los que viven en ese lugar, según sus rarezas (para las expediciones).
    Solo los del tema: en el catálogo conviven todos, y un lugar como «oceano» lo tienen varios."""
    azar = generador(azar)
    mobs = [m for m in de_tema(carpeta).values() if m.lugar == lugar]
    mob = azar.choices(mobs, weights=[RAREZAS[m.rareza].probabilidad for m in mobs])[0]
    return mob, azar.random() < PROB_BRILLANTE


# ---------- la colección de cada uno ----------

@dataclass(frozen=True)
class Entrada:
    mob: Mob
    cantidad: int
    brillantes: int

    @property
    def copias(self) -> int:
        return self.cantidad + self.brillantes


def de(db, com_id, user_id: str, carpeta: str | None = None) -> dict[str, Entrada]:
    """Lo que tiene de la colección del tema, por clave de mob (solo los que tiene)."""
    filas = db.filas("SELECT mob, cantidad, brillantes FROM coleccion WHERE com_id = ? AND user_id = ? "
                     "AND cantidad + brillantes > 0", (str(com_id), user_id))
    mobs = de_tema(carpeta)
    return {f["mob"]: Entrada(mobs[f["mob"]], f["cantidad"], f["brillantes"]) for f in filas if f["mob"] in mobs}


def distintos(db, com_id, user_id: str, carpeta: str | None = None) -> int:
    return len(de(db, com_id, user_id, carpeta))


def mejores(db, com_id, cantidad: int) -> list[tuple[str, str | None, int]]:
    """Los que más mobs distintos tienen: (user_id, nick, cuántos)."""
    filas = db.filas(
        "SELECT c.user_id, u.nickname, COUNT(*) AS n FROM coleccion c "
        "LEFT JOIN usuarios u ON u.com_id = c.com_id AND u.user_id = c.user_id "
        "WHERE c.com_id = ? AND c.cantidad + c.brillantes > 0 "
        "GROUP BY c.user_id ORDER BY n DESC, MIN(c.primera) ASC LIMIT ?",
        (str(com_id), cantidad))
    return [(f["user_id"], f["nickname"], f["n"]) for f in filas]


def _sumar(con, com_id, user_id: str, mob: str, cantidad: int, brillantes: int, ahora: int) -> None:
    con.execute(
        "INSERT INTO coleccion (com_id, user_id, mob, cantidad, brillantes, primera) VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT (com_id, user_id, mob) DO UPDATE SET cantidad = cantidad + excluded.cantidad, "
        "brillantes = brillantes + excluded.brillantes",
        (str(com_id), user_id, mob, cantidad, brillantes, ahora))


def _premiar_si_completa(db, com_id, user_id: str, carpeta: str | None = None) -> bool:
    """Si ya tiene todos los mobs del tema, le da los premios (una sola vez). True si es la
    primera vez."""
    if distintos(db, com_id, user_id, carpeta) < total(carpeta):
        return False
    nuevos = 0
    for articulo in PREMIOS_COMPLETA:
        cursor = db.ejecutar("INSERT OR IGNORE INTO compras (com_id, user_id, articulo) VALUES (?, ?, ?)",
                             (str(com_id), user_id, articulo))
        nuevos += cursor.rowcount
    if nuevos:
        titulos_amino.pedir(db, com_id, user_id, titulos_amino.COLECCIONISTA)
    return nuevos > 0


@dataclass(frozen=True)
class Hallazgo:
    mob: Mob
    brillante: bool
    #si es la primera vez que lo tiene
    nuevo: bool
    #cuántos tiene ahora de ese mob, y cuántos mobs distintos en total
    copias: int
    distintos: int
    #si con este ha completado la colección (y se ha llevado los premios)
    completada: bool


def guardar(db, com_id, user_id: str, mob: Mob, brillante: bool) -> Hallazgo:
    """Mete un mob en su colección."""
    antes = de(db, com_id, user_id, mob.tema).get(mob.clave)
    with db.transaccion() as con:
        _sumar(con, com_id, user_id, mob.clave, 0 if brillante else 1, 1 if brillante else 0, db.ahora())
    if antes is None:
        temporada.sumar(db, com_id, user_id, None, "mob_nuevo")
    completada = antes is None and _premiar_si_completa(db, com_id, user_id, mob.tema)
    return Hallazgo(mob, brillante, antes is None, (antes.copias if antes else 0) + 1,
                    distintos(db, com_id, user_id, mob.tema), completada)


# ---------- !explorar ----------

@dataclass(frozen=True)
class Espera:
    """Aún no toca la exploración gratis."""
    hasta: int
    pagadas_hoy: int


class Fallo(Enum):
    POBRE = "no le llegan las esmeraldas"
    TOPE = "ya pagó todas las exploraciones de hoy"


def _pagadas(db, com_id, user_id: str, dia: str) -> int:
    fila = db.fila("SELECT veces FROM exploraciones_pagadas WHERE com_id = ? AND user_id = ? AND dia = ?",
                   (str(com_id), user_id, dia))
    return fila["veces"] if fila else 0


def explorar(db, com_id, user_id: str, nickname: str | None, dia: str, pagar: bool = False,
             azar: random.Random | None = None, carpeta: str | None = None) -> Hallazgo | Espera | Fallo:
    """Una exploración. Si toca la gratis, es gratis (aunque pida pagar). Si no: sin pagar,
    devuelve cuándo toca; pagando, cobra si le llega y no ha pasado del tope del día."""
    ahora = db.ahora()
    hasta = db.espera(com_id, user_id, "explorar")
    if hasta > ahora:
        pagadas = _pagadas(db, com_id, user_id, dia)
        if not pagar:
            return Espera(hasta, pagadas)
        if pagadas >= MAX_PAGADAS_AL_DIA:
            return Fallo.TOPE
        if not db.cobrar_esmeraldas(com_id, user_id, PRECIO_EXPLORAR):
            return Fallo.POBRE
        db.ejecutar(
            "INSERT INTO exploraciones_pagadas (com_id, user_id, dia, veces) VALUES (?, ?, ?, 1) "
            "ON CONFLICT (com_id, user_id, dia) DO UPDATE SET veces = veces + 1",
            (str(com_id), user_id, dia))
    else:
        db.poner_espera(com_id, user_id, "explorar", ahora + ESPERA_GRATIS)
    mob, brillante = tirar(azar, carpeta=carpeta)
    return guardar(db, com_id, user_id, mob, brillante)


def pagadas_hoy(db, com_id, user_id: str, dia: str) -> int:
    return _pagadas(db, com_id, user_id, dia)


# ---------- liberar repetidos ----------

def liberar(db, com_id, user_id: str, mob: Mob, cantidad: int | None) -> tuple[int, int] | None:
    """Libera repetidos normales (nunca el último ni los brillantes) a cambio de esmeraldas.
    cantidad None: todos los repetidos. Devuelve (cuántos, esmeraldas), o None si no tiene
    repetidos que liberar."""
    entrada = de(db, com_id, user_id, mob.tema).get(mob.clave)
    if entrada is None:
        return None
    #si tiene alguno brillante, puede liberar todos los normales; si no, se queda con uno
    libres = entrada.cantidad if entrada.brillantes else entrada.cantidad - 1
    cuantos = libres if cantidad is None else min(cantidad, libres)
    if cuantos <= 0:
        return None
    esmeraldas = cuantos * RAREZAS[mob.rareza].valor
    with db.transaccion() as con:
        con.execute("UPDATE coleccion SET cantidad = cantidad - ? WHERE com_id = ? AND user_id = ? AND mob = ?",
                    (cuantos, str(com_id), user_id, mob.clave))
    db.pagar_esmeraldas(com_id, user_id, None, esmeraldas)
    return cuantos, esmeraldas


# ---------- intercambios ----------

@dataclass(frozen=True)
class Intercambio:
    de_id: str
    de_nick: str | None
    para_id: str
    para_nick: str | None
    #lo que da quien propone y lo que pide a cambio
    da: Mob
    pide: Mob


def _normales(db, com_id, user_id: str, mob: str) -> int:
    fila = db.fila("SELECT cantidad FROM coleccion WHERE com_id = ? AND user_id = ? AND mob = ?",
                   (str(com_id), user_id, mob))
    return fila["cantidad"] if fila else 0


def proponer(db, com_id, de_id: str, de_nick: str | None, para_id: str, para_nick: str | None,
             da: Mob, pide: Mob) -> str | None:
    """Deja un intercambio esperando respuesta. Devuelve None si va bien, o qué falla:
    "da" si quien propone no tiene ese mob, "pide" si la otra persona no lo tiene. Se cambian
    copias normales (las brillantes no se cambian)."""
    if _normales(db, com_id, de_id, da.clave) < 1:
        return "da"
    if _normales(db, com_id, para_id, pide.clave) < 1:
        return "pide"
    with db.transaccion() as con:
        #quien propone solo tiene un intercambio en marcha: el nuevo sustituye al anterior
        con.execute("DELETE FROM intercambios WHERE com_id = ? AND (de_id = ? OR para_id = ?)",
                    (str(com_id), de_id, para_id))
        con.execute("INSERT INTO intercambios (com_id, para_id, para_nick, de_id, de_nick, da, pide, caduca) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (str(com_id), para_id, para_nick, de_id, de_nick, da.clave, pide.clave,
                     db.ahora() + DURACION_INTERCAMBIO))
    return None


def quitar_pendiente(db, com_id, para_id: str) -> Intercambio | None:
    """El intercambio que ha recibido alguien (si sigue en plazo), y lo quita de la lista."""
    fila = db.fila("SELECT * FROM intercambios WHERE com_id = ? AND para_id = ?", (str(com_id), para_id))
    if fila is None:
        return None
    db.ejecutar("DELETE FROM intercambios WHERE com_id = ? AND para_id = ?", (str(com_id), para_id))
    mobs = catalogo()
    if fila["caduca"] <= db.ahora() or fila["da"] not in mobs or fila["pide"] not in mobs:
        return None
    return Intercambio(fila["de_id"], fila["de_nick"], fila["para_id"], fila["para_nick"],
                       mobs[fila["da"]], mobs[fila["pide"]])


def hacer(db, com_id, intercambio: Intercambio) -> list[str] | None:
    """Cambia los mobs. None si alguno ya no tiene el suyo. Devuelve quiénes han completado
    la colección con el cambio."""
    i = intercambio
    if _normales(db, com_id, i.de_id, i.da.clave) < 1 or _normales(db, com_id, i.para_id, i.pide.clave) < 1:
        return None
    ahora = db.ahora()
    with db.transaccion() as con:
        for quien, sale, entra in ((i.de_id, i.da, i.pide), (i.para_id, i.pide, i.da)):
            con.execute("UPDATE coleccion SET cantidad = cantidad - 1 WHERE com_id = ? AND user_id = ? AND mob = ?",
                        (str(com_id), quien, sale.clave))
            _sumar(con, com_id, quien, entra.clave, 1, 0, ahora)
    return [quien for quien in (i.de_id, i.para_id) if _premiar_si_completa(db, com_id, quien, i.da.tema)]
