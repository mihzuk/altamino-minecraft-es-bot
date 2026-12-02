"""Jefes comunitarios: de vez en cuando aparece un jefe en el chat que elige el staff y todos lo
atacan con !atacar. Tiene más vida cuanta más gente hay; si no lo vencen a tiempo, se escapa.

- Aparecen solos (hasta MAX_AL_DIA, con al menos MIN_ENTRE_JEFES entre uno y otro) y solo si
  el chat tiene vida: al menos MIN_PERSONAS escribiendo en los últimos minutos. El staff también
  puede sacar uno con !jefe invocar.
- Los golpes no se contestan uno a uno (inundarían el chat): el vigilante los junta y los cuenta
  en un solo mensaje cada pocos segundos, con la vida que le queda.
- El jefe contraataca cada CADA_CONTRAATAQUE: deja aturdidos a algunos de los que le pegan. Con
  escudo, a veces se para.
- Al vencerlo se reparte una bolsa de esmeraldas según el daño de cada uno, con extra para el
  golpe final y para quien más daño hizo (que además encuentra un mob épico o mejor).

El catálogo (nombre, vida, premio, frases, dibujo) está en bot/datos/temas/minecraft/jefes.json; las reglas
generales, aquí arriba. Todo se guarda en la base de datos, así un reinicio no pierde el combate.
"""

import random
import time
from dataclasses import dataclass
from functools import cache

from bot import datos
from bot.funciones.coleccion import coleccion
from bot.funciones.cuenta import titulos_amino
from bot.funciones.economia import reglas_economia
from bot.funciones.temporada import temporada
from bot.nucleo.aleatorio import generador

# ---------- los números ----------

#segundos que hay para vencerlo
DURACION = 15 * 60
#segundos entre dos !atacar de la misma persona
ESPERA_ATAQUE = 30
#probabilidad de golpe crítico (daño doble)
CRITICO = 0.10
#cada cuántos segundos contraataca, a cuántos como mucho y cuánto dura el aturdimiento
CADA_CONTRAATAQUE = 60
MAX_ATURDIDOS = 3
ATURDIDO = 60
#probabilidad de que el escudo pare el contraataque
PARA_ESCUDO = 0.5
#daño de cada golpe (mínimo, máximo) según el arma; None es el puño
ARMAS = {
    None: (3, 6),
    "espada_piedra": (6, 10),
    "espada_hierro": (10, 16),
    "espada_diamante": (16, 25),
}

#cuándo aparecen solos
MAX_AL_DIA = 2
MIN_ENTRE_JEFES = 4 * 3600
#el chat tiene que tener al menos MIN_PERSONAS escribiendo en los últimos MINUTOS_ACTIVIDAD
MIN_PERSONAS = 2
MINUTOS_ACTIVIDAD = 20
#con el chat activo, cuánto se tarda de media en aparecer (en segundos)
ESPERA_MEDIA = 45 * 60

#la vida es la del jefe por cada persona activa en la última hora (como mínimo, MIN_ACTIVOS)
MIN_ACTIVOS = 3

#premios: la bolsa es el premio del jefe por cada participante, repartida según el daño
PREMIO_MINIMO = 20
EXTRA_GOLPE_FINAL = 50
EXTRA_MEJOR = 100
#quien más daño hace encuentra un mob de esta rareza o mejor
RAREZA_PREMIO = "epico"
#lo que se gana al vencer a este jefe (claves de la TIENDA, exclusivas)
PREMIOS_EXCLUSIVOS = {"dragon": ("dragon", "marco_dragon")}

CLAVE_CHAT = "jefes_chat:"


# ---------- el catálogo ----------

@dataclass(frozen=True)
class Jefe:
    clave: str
    nombre: str
    #el paisaje de su tarjeta (bot/dibujo/escenas.py)
    lugar: str
    #vida y premio por persona; peso: lo fácil que es que salga
    vida: int
    premio: int
    peso: int
    icono: tuple
    aparece: str
    contraataque: str
    huye: str
    vencido: str
    #el tema de donde sale (bot/datos/temas/<tema>/jefes.json)
    tema: str = datos.TEMA_BASE


def _icono(datos_jefe: dict) -> tuple:
    #los que también son mobs de la colección usan la misma cara
    if "dibujo_de" in datos_jefe:
        return coleccion.catalogo()[datos_jefe["dibujo_de"]].icono
    colores = {letra: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for letra, c in datos_jefe["colores"].items()}
    return list(datos_jefe["dibujo"]), colores


@cache
def catalogo() -> dict[str, Jefe]:
    """Los jefes de todos los temas que traen jefes.json, por su clave (única entre todos). Un
    combate en marcha solo necesita la clave; el tema importa al elegir quién aparece."""
    jefes = {}
    for tema in datos.temas():
        if not datos.tiene(tema, "jefes.json"):
            continue
        for j in datos.cargar("jefes", tema)["jefes"]:
            jefes[j["clave"]] = Jefe(j["clave"], j["nombre"], j["lugar"], j["vida"], j["premio"], j["peso"],
                                     _icono(j), j["aparece"], j["contraataque"], j["huye"], j["vencido"], tema)
    return jefes


def de_tema(carpeta: str | None) -> list[Jefe]:
    """Los jefes de un tema (sin tema, los de siempre)."""
    tema = carpeta or datos.TEMA_BASE
    return [jefe for jefe in catalogo().values() if jefe.tema == tema]


def buscar(texto: str, carpeta: str | None = None) -> Jefe | None:
    """Un jefe del tema por su clave o su nombre; vale el principio del nombre ("dragón" es el
    Dragón del End)."""
    buscado = coleccion.normalizar(texto)
    for jefe in de_tema(carpeta):
        nombre = coleccion.normalizar(jefe.nombre)
        if buscado in (jefe.clave, nombre) or nombre.startswith(buscado + "_"):
            return jefe
    return None


# ---------- el chat de los jefes y la actividad ----------

def chat(db, com_id) -> str | None:
    return db.ajuste(CLAVE_CHAT + str(com_id))


def poner_chat(db, com_id, chat_id: str | None) -> None:
    db.guardar_ajuste(CLAVE_CHAT + str(com_id), chat_id)


class Actividad:
    """Quién ha escrito en cada chat y cuándo (solo en memoria: tras un reinicio se llena sola)."""

    def __init__(self, reloj=None):
        self._reloj = reloj or time.time
        self._ultimo: dict[str, dict[str, float]] = {}

    def registrar(self, chat_id: str, user_id: str) -> None:
        self._ultimo.setdefault(chat_id, {})[user_id] = self._reloj()

    def personas(self, chat_id: str, segundos: float) -> int:
        """Cuántas personas distintas han escrito en ese chat en los últimos segundos."""
        desde = self._reloj() - segundos
        chat_ = self._ultimo.get(chat_id, {})
        #de paso, se olvida a quien lleva más de una hora sin escribir
        for user_id in [u for u, t in chat_.items() if t < self._reloj() - 3600]:
            del chat_[user_id]
        return sum(1 for t in chat_.values() if t >= desde)


# ---------- el combate ----------

@dataclass(frozen=True)
class Combate:
    id: int
    com_id: str
    chat_id: str
    jefe: Jefe
    vida: int
    vida_max: int
    termina: int
    ultimo_contraataque: int


@dataclass(frozen=True)
class Luchador:
    user_id: str
    nickname: str | None
    dano: int


def _combate(fila) -> Combate | None:
    jefe = catalogo().get(fila["jefe"])
    if jefe is None:
        return None
    return Combate(fila["id"], fila["com_id"], fila["chat_id"], jefe, fila["vida"], fila["vida_max"], fila["termina"],
                   fila["ultimo_contraataque"])


def activo(db, com_id, chat_id: str) -> Combate | None:
    fila = db.fila("SELECT * FROM jefes WHERE com_id = ? AND chat_id = ? AND estado = 'activo'", (str(com_id), chat_id))
    return _combate(fila) if fila else None


def luchadores(db, combate: Combate) -> list[Luchador]:
    """Los que le han hecho daño, de más a menos."""
    filas = db.filas("SELECT user_id, nickname, dano FROM jefe_luchadores WHERE jefe_id = ? AND dano > 0 "
                     "ORDER BY dano DESC", (combate.id,))
    return [Luchador(f["user_id"], f["nickname"], f["dano"]) for f in filas]


def elegir(azar: random.Random | None = None, carpeta: str | None = None) -> Jefe:
    azar = generador(azar)
    jefes = de_tema(carpeta)
    return azar.choices(jefes, weights=[j.peso for j in jefes])[0]


def aparecer(db, com_id, chat_id: str, personas: int, jefe: Jefe | None = None,
             azar: random.Random | None = None, carpeta: str | None = None) -> Combate:
    """Saca un jefe en el chat. personas: cuántas han escrito en la última hora."""
    jefe = jefe or elegir(azar, carpeta)
    vida = jefe.vida * max(MIN_ACTIVOS, personas)
    ahora = db.ahora()
    cursor = db.ejecutar(
        "INSERT INTO jefes (com_id, chat_id, jefe, vida_max, vida, aparece, termina, ultimo_contraataque) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (str(com_id), chat_id, jefe.clave, vida, vida, ahora, ahora + DURACION, ahora))
    return Combate(cursor.lastrowid, str(com_id), chat_id, jefe, vida, vida, ahora + DURACION, ahora)


# ---------- !atacar ----------

@dataclass(frozen=True)
class Cansado:
    """Aún no puede volver a atacar: faltan tantos segundos."""
    segundos: int
    aturdido: bool


@dataclass(frozen=True)
class Premio:
    user_id: str
    nickname: str | None
    dano: int
    esmeraldas: int


@dataclass(frozen=True)
class Victoria:
    combate: Combate
    premios: list[Premio]
    golpe_final: str
    mejor: str
    #el mob que encuentra quien más daño hizo
    mob: coleccion.Hallazgo | None


@dataclass(frozen=True)
class Golpe:
    dano: int
    critico: bool
    arma: str | None
    vida: int
    victoria: Victoria | None = None


def arma(herramientas: set[str]) -> str | None:
    return reglas_economia.mejor_herramienta("atacar", herramientas)


def atacar(db, combate: Combate, user_id: str, nickname: str | None, herramientas: set[str],
           azar: random.Random | None = None) -> Golpe | Cansado:
    azar = generador(azar)
    ahora = db.ahora()
    fila = db.fila("SELECT ultimo_golpe, aturdido_hasta FROM jefe_luchadores WHERE jefe_id = ? AND user_id = ?",
                   (combate.id, user_id))
    if fila is not None:
        if fila["aturdido_hasta"] > ahora:
            return Cansado(fila["aturdido_hasta"] - ahora, aturdido=True)
        if fila["ultimo_golpe"] + ESPERA_ATAQUE > ahora:
            return Cansado(fila["ultimo_golpe"] + ESPERA_ATAQUE - ahora, aturdido=False)
    con = arma(herramientas)
    dano = azar.randint(*ARMAS[con])
    critico = azar.random() < CRITICO
    if critico:
        dano *= 2
    with db.transaccion() as sql:
        #la vida no baja de 0, y solo si sigue activo (por si dos golpes llegan a la vez)
        cursor = sql.execute("UPDATE jefes SET vida = MAX(vida - ?, 0) WHERE id = ? AND estado = 'activo'",
                             (dano, combate.id))
        if cursor.rowcount == 0:
            return Cansado(0, aturdido=False)
        sql.execute(
            "INSERT INTO jefe_luchadores (jefe_id, user_id, nickname, dano, ultimo_golpe) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT (jefe_id, user_id) DO UPDATE SET dano = dano + excluded.dano, "
            "ultimo_golpe = excluded.ultimo_golpe, nickname = COALESCE(excluded.nickname, nickname)",
            (combate.id, user_id, nickname, dano, ahora))
        vida = sql.execute("SELECT vida FROM jefes WHERE id = ?", (combate.id,)).fetchone()["vida"]
        if vida > 0:
            sql.execute("INSERT INTO jefe_golpes (jefe_id, nickname, dano, critico) VALUES (?, ?, ?, ?)",
                        (combate.id, nickname, dano, int(critico)))
        else:
            sql.execute("UPDATE jefes SET estado = 'vencido' WHERE id = ?", (combate.id,))
            sql.execute("DELETE FROM jefe_golpes WHERE jefe_id = ?", (combate.id,))
    victoria = _vencer(db, combate, user_id, azar) if vida == 0 else None
    return Golpe(dano, critico, con, vida, victoria)


def repartir(danos: dict[str, int], bolsa: int, minimo: int = PREMIO_MINIMO) -> dict[str, int]:
    """La bolsa repartida según el daño de cada uno, con un mínimo por participar."""
    total = sum(danos.values()) or 1
    return {quien: max(minimo, round(bolsa * dano / total)) for quien, dano in danos.items()}


def _vencer(db, combate: Combate, golpe_final: str, azar: random.Random) -> Victoria:
    todos = luchadores(db, combate)
    bolsa = combate.jefe.premio * len(todos)
    reparto = repartir({luchador.user_id: luchador.dano for luchador in todos}, bolsa)
    mejor = todos[0].user_id
    reparto[golpe_final] = reparto.get(golpe_final, 0) + EXTRA_GOLPE_FINAL
    reparto[mejor] += EXTRA_MEJOR
    premios = [Premio(luchador.user_id, luchador.nickname, luchador.dano, reparto[luchador.user_id])
               for luchador in todos]
    for premio in premios:
        db.pagar_esmeraldas(combate.com_id, premio.user_id, premio.nickname, premio.esmeraldas)
        temporada.sumar(db, combate.com_id, premio.user_id, premio.nickname, "jefe")
        for articulo in PREMIOS_EXCLUSIVOS.get(combate.jefe.clave, ()):
            db.ejecutar("INSERT OR IGNORE INTO compras (com_id, user_id, articulo) VALUES (?, ?, ?)",
                        (combate.com_id, premio.user_id, articulo))
        if combate.jefe.clave == "dragon":
            #y, si Bigotes es staff, el título de verdad en su perfil de AltAmino
            titulos_amino.pedir(db, combate.com_id, premio.user_id, titulos_amino.DRAGON)
    #quien más daño hizo encuentra un mob, si el tema del jefe tiene colección
    hallazgo = None
    if datos.tiene(combate.jefe.tema, "mobs.json"):
        mob, brillante = coleccion.tirar(azar, minima=RAREZA_PREMIO, carpeta=combate.jefe.tema)
        hallazgo = coleccion.guardar(db, combate.com_id, mejor, mob, brillante)
    return Victoria(combate, premios, golpe_final, mejor, hallazgo)


# ---------- lo que pasa solo (lo mira el vigilante) ----------

@dataclass(frozen=True)
class Aparicion:
    combate: Combate


@dataclass(frozen=True)
class GolpeContado:
    nickname: str | None
    dano: int
    critico: bool


@dataclass(frozen=True)
class Contraataque:
    #a quién ha aturdido y quién lo ha parado con el escudo
    aturdidos: list[str | None]
    parados: list[str | None]


@dataclass(frozen=True)
class Resumen:
    combate: Combate
    golpes: list[GolpeContado]
    contraataque: Contraataque | None


@dataclass(frozen=True)
class Huida:
    combate: Combate
    luchadores: list[Luchador]


def _contraatacar(db, combate: Combate, ahora: int, azar: random.Random) -> Contraataque | None:
    #solo a quien ha pegado hace poco (los que se fueron no se enteran)
    filas = db.filas("SELECT user_id, nickname, aturdido_hasta FROM jefe_luchadores WHERE jefe_id = ? "
                     "AND ultimo_golpe >= ?", (combate.id, ahora - 2 * CADA_CONTRAATAQUE))
    candidatos = [f for f in filas if f["aturdido_hasta"] <= ahora]
    db.ejecutar("UPDATE jefes SET ultimo_contraataque = ? WHERE id = ?", (ahora, combate.id))
    if not candidatos:
        return None
    aturdidos, parados = [], []
    for fila in azar.sample(candidatos, min(len(candidatos), azar.randint(1, MAX_ATURDIDOS))):
        if "escudo" in db.herramientas(combate.com_id, fila["user_id"]) and azar.random() < PARA_ESCUDO:
            parados.append(fila["nickname"])
            continue
        db.ejecutar("UPDATE jefe_luchadores SET aturdido_hasta = ? WHERE jefe_id = ? AND user_id = ?",
                    (ahora + ATURDIDO, combate.id, fila["user_id"]))
        aturdidos.append(fila["nickname"])
    return Contraataque(aturdidos, parados)


def _revisar_combate(db, fila, ahora: int, azar: random.Random):
    combate = _combate(fila)
    if combate is None:
        db.ejecutar("UPDATE jefes SET estado = 'escapado' WHERE id = ?", (fila["id"],))
        return None
    if ahora >= combate.termina:
        db.ejecutar("UPDATE jefes SET estado = 'escapado' WHERE id = ?", (combate.id,))
        db.ejecutar("DELETE FROM jefe_golpes WHERE jefe_id = ?", (combate.id,))
        return Huida(combate, luchadores(db, combate))
    golpes = db.filas("SELECT id, nickname, dano, critico FROM jefe_golpes WHERE jefe_id = ? ORDER BY id",
                      (combate.id,))
    if golpes:
        db.ejecutar("DELETE FROM jefe_golpes WHERE jefe_id = ? AND id <= ?", (combate.id, golpes[-1]["id"]))
    contraataque = None
    if ahora - combate.ultimo_contraataque >= CADA_CONTRAATAQUE:
        contraataque = _contraatacar(db, combate, ahora, azar)
    if not golpes and contraataque is None:
        return None
    return Resumen(combate, [GolpeContado(g["nickname"], g["dano"], bool(g["critico"])) for g in golpes],
                   contraataque)


def toca_aparecer(db, com_id, chat_id: str, actividad: Actividad, ahora: int, intervalo: float,
                  azar: random.Random) -> bool:
    """Si en esta revisión aparece un jefe solo en ese chat."""
    if activo(db, com_id, chat_id) is not None:
        return False
    recientes = db.filas("SELECT aparece FROM jefes WHERE com_id = ? AND aparece > ?", (str(com_id), ahora - 86400))
    if len(recientes) >= MAX_AL_DIA or any(f["aparece"] > ahora - MIN_ENTRE_JEFES for f in recientes):
        return False
    if actividad.personas(chat_id, MINUTOS_ACTIVIDAD * 60) < MIN_PERSONAS:
        return False
    return azar.random() < intervalo / ESPERA_MEDIA


def revisar(db, actividad: Actividad, intervalo: float, azar: random.Random | None = None,
            carpeta_de=lambda com_id: None, encendido=lambda com_id: True) -> list:
    """Lo que hay que anunciar ahora: jefes que aparecen, golpes y contraataques, y jefes que se
    escapan. intervalo: cada cuántos segundos se llama (para la probabilidad de aparecer).
    carpeta_de(com_id) da el tema de cada comunidad, para que aparezcan sus jefes."""
    azar = generador(azar)
    ahora = db.ahora()
    sucesos = []
    for fila in db.filas("SELECT * FROM jefes WHERE estado = 'activo' ORDER BY id"):
        suceso = _revisar_combate(db, fila, ahora, azar)
        if suceso is not None:
            sucesos.append(suceso)
    for clave, chat_id in db.ajustes_que_empiezan(CLAVE_CHAT).items():
        com_id = clave.removeprefix(CLAVE_CHAT)
        #si el staff apagó los jefes en esa comunidad, ya no aparecen solos
        if encendido(com_id) and toca_aparecer(db, com_id, chat_id, actividad, ahora, intervalo, azar):
            personas = actividad.personas(chat_id, 3600)
            carpeta = carpeta_de(com_id)
            if de_tema(carpeta):
                sucesos.append(Aparicion(aparecer(db, com_id, chat_id, personas, azar=azar, carpeta=carpeta)))
    return sucesos


def vencidos(db, com_id, cantidad: int) -> list[tuple[str, str | None, int]]:
    """Los que han ayudado a vencer más jefes: (user_id, nick, cuántos)."""
    filas = db.filas(
        "SELECT l.user_id, MAX(l.nickname) AS nickname, COUNT(*) AS n FROM jefe_luchadores l "
        "JOIN jefes j ON j.id = l.jefe_id WHERE j.com_id = ? AND j.estado = 'vencido' AND l.dano > 0 "
        "GROUP BY l.user_id ORDER BY n DESC, SUM(l.dano) DESC LIMIT ?", (str(com_id), cantidad))
    return [(f["user_id"], f["nickname"], f["n"]) for f in filas]
