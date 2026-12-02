"""El dato curioso de Minecraft: !dato da uno al azar y, si el staff elige un chat
(!dato aquí), Bigotes publica uno cada día a mediodía. Los del día van en un orden fijo, así no
se repiten hasta haber salido todos."""

import random

from bot import datos
from bot.nucleo import tiempo
from bot.nucleo.aleatorio import generador

HORA_PUBLICACION = 12
CLAVE_CHAT = "dato_chat:"
CLAVE_HECHO = "dato_hecho:"


def todas(carpeta: str | None = None) -> list[str]:
    """Los datos curiosos del tema de la comunidad."""
    return datos.cargar("curiosidades", carpeta)["curiosidades"]


def al_azar(azar: random.Random | None = None, carpeta: str | None = None) -> str:
    return generador(azar).choice(todas(carpeta))


def del_dia(dia=None, carpeta: str | None = None) -> str:
    """La de un día: todas salen una vez antes de repetirse."""
    lista = todas(carpeta)
    orden = list(range(len(lista)))
    random.Random(302).shuffle(orden)
    return lista[orden[(dia or tiempo.hoy()).toordinal() % len(lista)]]


def chat(db, com_id) -> str | None:
    return db.ajuste(CLAVE_CHAT + str(com_id))


def poner_chat(db, com_id, chat_id: str | None) -> None:
    db.guardar_ajuste(CLAVE_CHAT + str(com_id), chat_id)


def toca_publicar(db) -> list[tuple[str, str]]:
    """(comunidad, chat) donde toca el dato de hoy. Queda marcado como publicado al devolverlo."""
    if tiempo.ahora().hour < HORA_PUBLICACION:
        return []
    hoy = tiempo.hoy().isoformat()
    pendientes = []
    for clave, chat_id in db.ajustes_que_empiezan(CLAVE_CHAT).items():
        com_id = clave.removeprefix(CLAVE_CHAT)
        if db.ajuste(CLAVE_HECHO + com_id) == hoy:
            continue
        db.guardar_ajuste(CLAVE_HECHO + com_id, hoy)
        pendientes.append((com_id, chat_id))
    return pendientes
