"""Rankings de la comunidad: los nativos de AltAmino y los que cuenta Bigotes."""

from dataclasses import dataclass

#tipos de ranking de AltAmino (rankingType en su servidor)
NATIVO_DIA = 1
NATIVO_SEMANA = 2
NATIVO_REPUTACION = 3

#cuántos puestos se muestran
PUESTOS = 10

#qué se puede escribir después de !top y qué ranking es
TIPOS = {
    "": "reputacion",
    "reputacion": "reputacion", "reputación": "reputacion", "total": "reputacion", "rep": "reputacion",
    "dia": "dia", "día": "dia", "hoy": "dia",
    "semana": "semana",
    "trivia": "trivia",
    "mensajes": "mensajes", "chat": "mensajes",
}

#ranking de AltAmino que corresponde a cada tipo nativo
NATIVOS = {"reputacion": NATIVO_REPUTACION, "dia": NATIVO_DIA, "semana": NATIVO_SEMANA}


@dataclass(frozen=True)
class Puesto:
    nombre: str | None
    #lo que se muestra al lado del nombre: reputación, aciertos o mensajes
    valor: float
    nivel: int | None = None


async def ranking_nativo(sub_client, com_id, tipo: int, cantidad: int = PUESTOS) -> list[Puesto]:
    """Pide el ranking a AltAmino. La librería no trae esta función, así que llamo yo al servidor."""
    ruta = f"/x{com_id}/s/community/leaderboard?rankingType={tipo}&start=0&size={cantidad}"
    respuesta = await sub_client.req.make_async_request("GET", ruta)
    datos = await respuesta.json()
    return [
        Puesto(u.get("nickname"), float(u.get("reputation") or 0), u.get("level"))
        for u in datos.get("userProfileList", [])
    ]
