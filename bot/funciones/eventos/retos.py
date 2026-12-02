"""El reto semanal de construcción. Cada lunes Bigotes propone un tema en el chat que elija el
staff (!reto aquí). De lunes a viernes se entrega con !entregar y el enlace al blog o la foto de
la construcción; el sábado y el domingo se vota con !votarreto. El lunes siguiente se anuncian
los ganadores (esmeraldas y el título exclusivo «Arquitecto de la semana») y empieza otro reto.

Todo está en la base de datos, así que un reinicio no pierde nada: si el bot estuvo apagado el
lunes, el reto empieza en cuanto vuelve.
"""

import random
import time
from dataclasses import dataclass
from datetime import timedelta

from bot import datos
from bot.funciones.cuenta import titulos_amino
from bot.funciones.eventos.resumen import semana
from bot.funciones.temporada import temporada
from bot.nucleo import tiempo
from bot.nucleo.aleatorio import generador

#el reto empieza el lunes (0) a esta hora; de sábado (5) en adelante se vota
HORA_INICIO = 10
DIA_VOTACION = 5
PREMIO_GANADOR = 300
PREMIO_PARTICIPAR = 25
TITULO_GANADOR = "arquitecto"
#cuántos temas recientes no se repiten
SIN_REPETIR = 10
CLAVE_CHAT = "reto_chat:"


@dataclass(frozen=True)
class Reto:
    com_id: str
    semana: str
    tema: str
    chat_id: str


@dataclass(frozen=True)
class Entrega:
    numero: int
    user_id: str
    nickname: str | None
    enlace: str
    votos: int = 0


@dataclass(frozen=True)
class Resultado:
    reto: Reto
    entregas: list[Entrega]
    ganadores: list[Entrega]


def temas(carpeta: str | None = None) -> list[str]:
    """Los temas del reto en el tema de la comunidad (su retos.json)."""
    return datos.cargar("retos", carpeta)["temas"]


def chat(db, com_id) -> str | None:
    return db.ajuste(CLAVE_CHAT + str(com_id))


def poner_chat(db, com_id, chat_id: str | None) -> None:
    db.guardar_ajuste(CLAVE_CHAT + str(com_id), chat_id)


def fase() -> str:
    """"entregas" de lunes a viernes; "votacion" el fin de semana."""
    return "votacion" if tiempo.ahora().weekday() >= DIA_VOTACION else "entregas"


def _reto(fila) -> Reto:
    return Reto(fila["com_id"], fila["semana"], fila["tema"], fila["chat_id"])


def actual(db, com_id) -> Reto | None:
    fila = db.fila("SELECT * FROM retos WHERE com_id = ? AND semana = ?", (str(com_id), semana()))
    return _reto(fila) if fila else None


def empezar(db, com_id, chat_id: str, azar: random.Random | None = None, tema: str | None = None,
            carpeta: str | None = None) -> Reto:
    """Empieza (o cambia) el reto de esta semana, con un tema que no haya salido hace poco."""
    if tema is None:
        recientes = {f["tema"] for f in db.filas(
            "SELECT tema FROM retos WHERE com_id = ? ORDER BY semana DESC LIMIT ?", (str(com_id), SIN_REPETIR))}
        posibles = [t for t in temas(carpeta) if t not in recientes] or temas(carpeta)
        tema = generador(azar).choice(posibles)
    db.ejecutar("INSERT INTO retos (com_id, semana, tema, chat_id) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (com_id, semana) DO UPDATE SET tema = excluded.tema, chat_id = excluded.chat_id",
                (str(com_id), semana(), tema, chat_id))
    return Reto(str(com_id), semana(), tema, chat_id)


def entregas(db, com_id, semana_reto: str | None = None) -> list[Entrega]:
    """Las entregas numeradas por orden de llegada, con sus votos."""
    filas = db.filas(
        "SELECT e.user_id, e.nickname, e.enlace, "
        "(SELECT COUNT(*) FROM reto_votos v WHERE v.com_id = e.com_id AND v.semana = e.semana "
        " AND v.autor_id = e.user_id) AS votos "
        "FROM reto_entregas e WHERE e.com_id = ? AND e.semana = ? ORDER BY e.rowid",
        (str(com_id), semana_reto or semana()))
    return [Entrega(i, f["user_id"], f["nickname"], f["enlace"], f["votos"]) for i, f in enumerate(filas, 1)]


def entregar(db, com_id, user_id: str, nick: str | None, enlace: str) -> bool:
    """Guarda (o cambia) la entrega de esta semana. True si es nueva."""
    nueva = db.fila("SELECT 1 FROM reto_entregas WHERE com_id = ? AND semana = ? AND user_id = ?",
                    (str(com_id), semana(), user_id)) is None
    db.ejecutar("INSERT INTO reto_entregas (com_id, semana, user_id, nickname, enlace, entregada) "
                "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (com_id, semana, user_id) DO UPDATE SET "
                "enlace = excluded.enlace, nickname = excluded.nickname",
                (str(com_id), semana(), user_id, nick, enlace, int(time.time())))
    return nueva


def votar(db, com_id, votante_id: str, numero: int) -> Entrega | str:
    """Vota una entrega (se puede cambiar el voto). Devuelve la entrega, o "no-existe" / "propia"."""
    lista = entregas(db, com_id)
    if not 1 <= numero <= len(lista):
        return "no-existe"
    elegida = lista[numero - 1]
    if elegida.user_id == votante_id:
        return "propia"
    db.ejecutar("INSERT INTO reto_votos (com_id, semana, votante_id, autor_id) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (com_id, semana, votante_id) DO UPDATE SET autor_id = excluded.autor_id",
                (str(com_id), semana(), votante_id, elegida.user_id))
    return elegida


def cerrar(db, reto: Reto) -> Resultado:
    """Cierra un reto y reparte los premios: a cada participante un poco, y a quien tenga más
    votos (si hay empate, a todos) el premio grande y el título."""
    lista = entregas(db, reto.com_id, reto.semana)
    maximo = max((e.votos for e in lista), default=0)
    ganadores = [e for e in lista if maximo > 0 and e.votos == maximo]
    for entrega in lista:
        premio = PREMIO_GANADOR if entrega in ganadores else PREMIO_PARTICIPAR
        db.pagar_esmeraldas(reto.com_id, entrega.user_id, entrega.nickname, premio)
    for ganador in ganadores:
        temporada.sumar(db, reto.com_id, ganador.user_id, ganador.nickname, "reto")
        titulos_amino.pedir(db, reto.com_id, ganador.user_id, titulos_amino.ARQUITECTO)
        db.ejecutar("INSERT OR IGNORE INTO compras (com_id, user_id, articulo) VALUES (?, ?, ?)",
                    (reto.com_id, ganador.user_id, TITULO_GANADOR))
    db.ejecutar("UPDATE retos SET cerrado = 1 WHERE com_id = ? AND semana = ?", (reto.com_id, reto.semana))
    return Resultado(reto, lista, ganadores)


def toca(db, azar: random.Random | None = None, carpeta_de=lambda com_id: None,
         encendido=lambda com_id: True) -> list[tuple[list[Resultado], Reto]]:
    """Lo que hay que anunciar ahora en cada comunidad con chat de retos: los retos anteriores
    que siguen abiertos (se cierran aquí) y el reto nuevo de esta semana, si aún no ha empezado.
    El reto nuevo espera al lunes a HORA_INICIO (o empieza ya si es más tarde en la semana)."""
    ahora = tiempo.ahora()
    if ahora.weekday() == 0 and ahora.hour < HORA_INICIO:
        return []
    anuncios = []
    for clave, chat_id in db.ajustes_que_empiezan(CLAVE_CHAT).items():
        com_id = clave.removeprefix(CLAVE_CHAT)
        #si el staff apagó el reto en esa comunidad, se queda como esté hasta que lo encienda
        if not encendido(com_id) or actual(db, com_id) is not None:
            continue
        abiertos = db.filas("SELECT * FROM retos WHERE com_id = ? AND cerrado = 0 AND semana < ? ORDER BY semana",
                            (com_id, semana()))
        resultados = [cerrar(db, _reto(f)) for f in abiertos]
        anuncios.append((resultados, empezar(db, com_id, chat_id, azar, carpeta=carpeta_de(com_id))))
    return anuncios


def falta() -> str:
    """Cuánto falta para que acaben las entregas (o la votación), escrito."""
    ahora = tiempo.ahora()
    if fase() == "entregas":
        limite = (ahora + timedelta(days=DIA_VOTACION - ahora.weekday())).replace(
            hour=0, minute=0, second=0, microsecond=0)
    else:
        limite = (ahora + timedelta(days=7 - ahora.weekday())).replace(
            hour=HORA_INICIO, minute=0, second=0, microsecond=0)
    return tiempo.escribir_duracion((limite - ahora).total_seconds())
