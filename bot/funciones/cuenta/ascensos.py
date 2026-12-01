"""Bigotes acepta solo las invitaciones a curador o a líder que le manda el staff.

Cuando el staff asciende a alguien, AltAmino le manda un aviso que hay que aceptar (en la app,
en las notificaciones). El vigilante los mira cada pocos minutos y acepta los de curador y
líder. Nunca acepta ser agente ni dueño de la comunidad, ni nada que no reconozca: solo vale lo
que está en la lista de permitidos y no tiene ninguna palabra prohibida.

Comprobado en vivo (2026-12-01): la invitación llega como type 2 con el título "Curator
invitation" y se acepta con POST /x{com}/s/notice/{id}/accept.
"""

from bot.funciones.moderacion.moderacion import normalizar

#tipo de aviso de AltAmino que es una invitación al staff
INVITACION = 2
#lo que se acepta (en el título del aviso) y lo que no se acepta nunca, aunque salga lo otro
RANGOS = {"curator": "curador", "curador": "curador", "leader": "líder", "lider": "líder"}
NUNCA = ("agent", "agente", "owner", "dueno", "propietario", "transfer", "host", "anfitrion")


def rango_aceptable(aviso: dict) -> str | None:
    """"curador" o "líder" si es una invitación que Bigotes puede aceptar; si no, None."""
    if aviso.get("type") != INVITACION:
        return None
    titulo = normalizar(aviso.get("title") or "")
    if any(palabra in titulo for palabra in NUNCA):
        return None
    for palabra, rango in RANGOS.items():
        if palabra in titulo.split():
            return rango
    return None


def fue_bien(respuesta: dict) -> bool:
    return (respuesta or {}).get("api:statuscode", 0) == 0
