"""La granja: cada miembro tiene unas parcelas donde planta (pagando las semillas) y, pasadas
unas horas, cosecha. Lo cosechado son materiales que se venden con !vender.

Todo está en la base de datos con la hora a la que estará listo, así que no hace falta ninguna
tarea en segundo plano: al mirar la granja se ve qué está listo.
"""

import random
from dataclasses import dataclass

from bot.funciones.economia import reglas_economia
from bot.funciones.temporada import temporada
from bot.nucleo.aleatorio import generador


@dataclass(frozen=True)
class Cultivo:
    nombre: str
    #lo que cuestan las semillas, cuántas horas tarda y cuánto da (mínimo, máximo)
    semillas: int
    horas: float
    cosecha: tuple[int, int]


#la clave es el material que da (bot/funciones/economia/reglas_economia.py, con su precio de venta). Lo
#que se gana de media es algo más que las semillas: compensa volver a cosechar
CULTIVOS = {
    "trigo": Cultivo("Trigo", 5, 2, (3, 5)),
    "patata": Cultivo("Patatas", 10, 3, (3, 6)),
    "zanahoria": Cultivo("Zanahorias", 10, 3, (3, 5)),
    "calabaza": Cultivo("Calabaza", 25, 6, (1, 2)),
    "sandia": Cultivo("Sandía", 40, 8, (3, 5)),
}
PARCELAS = 3


@dataclass(frozen=True)
class Parcela:
    numero: int
    cultivo: str | None
    #segundos que faltan (0 si está lista); None si está vacía
    falta: int | None


def parcelas(db, com_id, user_id: str) -> list[Parcela]:
    ahora = db.ahora()
    filas = {f["parcela"]: f for f in db.filas("SELECT parcela, cultivo, listo FROM granja WHERE com_id = ? AND "
                                                "user_id = ?", (str(com_id), user_id))}
    lista = []
    for numero in range(1, PARCELAS + 1):
        fila = filas.get(numero)
        if fila is None or fila["cultivo"] not in CULTIVOS:
            lista.append(Parcela(numero, None, None))
        else:
            lista.append(Parcela(numero, fila["cultivo"], max(0, fila["listo"] - ahora)))
    return lista


def buscar(texto: str) -> str | None:
    """El cultivo por su clave o su nombre ("patatas", "sandía"...)."""
    buscado = reglas_economia.leer_material(texto)
    if buscado in CULTIVOS:
        return buscado
    return reglas_economia.buscar(CULTIVOS, texto)


class SinSitio(Exception):
    pass


def plantar(db, com_id, user_id: str, cultivo: str) -> Parcela | None:
    """Planta en la primera parcela vacía, pagando las semillas. None si no le llegan las
    esmeraldas; SinSitio si no tiene parcelas libres."""
    libre = next((p for p in parcelas(db, com_id, user_id) if p.cultivo is None), None)
    if libre is None:
        raise SinSitio
    datos = CULTIVOS[cultivo]
    if not db.cobrar_esmeraldas(com_id, user_id, datos.semillas):
        return None
    segundos = round(datos.horas * 3600)
    db.ejecutar("INSERT INTO granja (com_id, user_id, parcela, cultivo, listo) VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT (com_id, user_id, parcela) DO UPDATE SET cultivo = excluded.cultivo, "
                "listo = excluded.listo", (str(com_id), user_id, libre.numero, cultivo, db.ahora() + segundos))
    return Parcela(libre.numero, cultivo, segundos)


def cosechar(db, com_id, user_id: str, azar: random.Random | None = None) -> dict[str, int]:
    """Recoge todo lo que esté listo y lo guarda en el inventario. Lo recogido, por material."""
    azar = generador(azar)
    listas = [p for p in parcelas(db, com_id, user_id) if p.cultivo is not None and p.falta == 0]
    recogido: dict[str, int] = {}
    for parcela in listas:
        cultivo = parcela.cultivo
        if cultivo is None:
            continue
        minimo, maximo = CULTIVOS[cultivo].cosecha
        recogido[cultivo] = recogido.get(cultivo, 0) + azar.randint(minimo, maximo)
    if not recogido:
        return {}
    with db.transaccion() as con:
        for parcela in listas:
            con.execute("DELETE FROM granja WHERE com_id = ? AND user_id = ? AND parcela = ?",
                        (str(com_id), user_id, parcela.numero))
        con.execute("INSERT INTO granja_cosechas (com_id, user_id, veces) VALUES (?, ?, ?) "
                    "ON CONFLICT (com_id, user_id) DO UPDATE SET veces = veces + excluded.veces",
                    (str(com_id), user_id, len(listas)))
    db.guardar_materiales(com_id, user_id, recogido)
    temporada.sumar(db, com_id, user_id, None, "cosecha", veces=len(listas))
    return recogido
