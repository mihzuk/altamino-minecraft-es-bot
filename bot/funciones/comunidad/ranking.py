"""Rankings de la comunidad: los nativos de AltAmino y los que cuenta Bigotes."""

import time
from dataclasses import dataclass

from bot.amino import api

#tipos de ranking de AltAmino (rankingType en su servidor)
NATIVO_DIA = 1
NATIVO_SEMANA = 2
NATIVO_REPUTACION = 3
NATIVO_CHECKIN = 4
NATIVO_QUIZ = 5

#cuántos puestos se muestran
PUESTOS = 10
#cuánto se recuerda un ranking de AltAmino, para no volver a pedirlo si lo piden seguido
DURACION_MEMORIA = 60

#qué se puede escribir después de !top (o de !top-) y qué ranking es
TIPOS = {
    "": "reputacion",
    "reputacion": "reputacion", "reputación": "reputacion", "total": "reputacion", "rep": "reputacion",
    "dia": "dia", "día": "dia", "hoy": "dia",
    "semana": "semana", "actividad": "semana",
    "check": "check", "checkin": "check", "check-in": "check",
    "quiz": "quiz", "quizzes": "quiz", "quizes": "quiz",
    "trivia": "trivia",
    "mensajes": "mensajes", "chat": "mensajes",
    "gracias": "gracias", "agradecimientos": "gracias",
    "esmeraldas": "esmeraldas", "ricos": "esmeraldas",
    "coleccion": "coleccion", "colección": "coleccion", "mobs": "coleccion",
    "jefes": "jefes", "jefe": "jefes",
}

#cada ranking con su comando propio: !top-rep, !top-actividad...
COMANDOS_TOP = ("rep", "actividad", "dia", "semana", "check", "quiz", "trivia", "mensajes",
                "gracias", "esmeraldas", "coleccion", "jefes")
#los rankings que necesitan unos datos del tema: la colección (mobs.json) y los jefes (jefes.json)
REQUIERE_TOP = {"coleccion": "mobs", "jefes": "jefes"}

#ranking de AltAmino que corresponde a cada tipo nativo
NATIVOS = {"reputacion": NATIVO_REPUTACION, "dia": NATIVO_DIA, "semana": NATIVO_SEMANA,
           "check": NATIVO_CHECKIN, "quiz": NATIVO_QUIZ}


@dataclass(frozen=True)
class Puesto:
    nombre: str | None
    #lo que se muestra al lado del nombre: reputación, aciertos o mensajes
    valor: float
    nivel: int | None = None
    #enlace de la foto de perfil, para la tarjeta
    foto: str | None = None
    #días seguidos de check-in (para el ranking de check-in)
    checkin: int = 0


#(comunidad, tipo) -> (puestos, cuándo se pidieron)
_memoria: dict[tuple[str, int], tuple[list[Puesto], float]] = {}


async def ranking_nativo(sub_client, com_id, tipo: int, cantidad: int = PUESTOS) -> list[Puesto]:
    """Pide el ranking a AltAmino.

    Se recuerda un minuto: si varios lo piden seguido, solo se pregunta una vez.
    """
    clave = (str(com_id), tipo)
    guardado = _memoria.get(clave)
    if guardado and time.time() - guardado[1] < DURACION_MEMORIA:
        return guardado[0]
    perfiles = await api.ranking(sub_client, com_id, tipo, cantidad)
    puestos = [
        Puesto(u.get("nickname"), float(u.get("reputation") or 0), u.get("level"), u.get("icon"),
               int(u.get("consecutiveCheckInDays") or 0))
        for u in perfiles
    ]
    _memoria[clave] = (puestos, time.time())
    return puestos


def olvidar() -> None:
    """Borra la memoria de rankings (para las pruebas)."""
    _memoria.clear()
