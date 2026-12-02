"""El tutorial (!empezar): unos primeros pasos para conocer a Bigotes, con premio al acabarlos.

Los pasos no se apuntan a mano: cada uno es una consulta que dice si ya lo ha hecho (como los
logros), así cuenta lo que hizo antes de abrir el tutorial y no hay que tocar cada comando.
"""

from dataclasses import dataclass

from bot.comandos.base import disponible
from bot.nucleo.temas import MINECRAFT, Tema


@dataclass(frozen=True)
class Paso:
    clave: str
    #qué hay que hacer y con qué comando (sin el !)
    texto: str
    comando: str
    #devuelve un número > 0 si ya lo ha hecho; recibe (comunidad, usuario)
    consulta: str


PASOS = (
    Paso("diario", "Cobra tu recompensa diaria", "diario",
         "SELECT COUNT(*) AS n FROM diario WHERE com_id = ? AND user_id = ?"),
    Paso("materiales", "Consigue materiales (o con !pescar y !talar)", "minar",
         "SELECT COUNT(*) AS n FROM esperas WHERE com_id = ? AND user_id = ? "
         "AND accion IN ('minar', 'pescar', 'talar')"),
    Paso("herramienta", "Craftea tu primera herramienta (mira !recetas)", "craftear pico de piedra",
         "SELECT COUNT(*) AS n FROM herramientas WHERE com_id = ? AND user_id = ?"),
    Paso("mob", "Encuentra tu primer mob", "explorar",
         "SELECT COUNT(*) AS n FROM coleccion WHERE com_id = ? AND user_id = ?"),
    Paso("gatito", "Cuida a Bigotes", "jugar",
         "SELECT COUNT(*) AS n FROM gatito_cuidados WHERE com_id = ? AND user_id = ?"),
    Paso("gracias", "Dale las gracias a alguien que te ayude", "gracias @alguien",
         "SELECT COUNT(*) AS n FROM gracias_dadas WHERE com_id = ? AND de_id = ?"),
    Paso("compra", "Compra algo en la tienda", "tienda",
         "SELECT COUNT(*) AS n FROM compras WHERE com_id = ? AND user_id = ?"),
)

#lo que se gana al acabarlo: esmeraldas y un título exclusivo (clave de la TIENDA)
PREMIO = 250
TITULO = "aventurero"


def progreso(db, com_id, user_id: str, tema: Tema = MINECRAFT) -> list[tuple[Paso, bool]]:
    """Los pasos que hay en esta comunidad (en Sonic no se mina ni se explora) y si están hechos."""
    return [(paso, (db.fila(paso.consulta, (str(com_id), user_id))["n"] or 0) > 0)
            for paso in PASOS if disponible(paso.comando, tema)]


def terminado(db, com_id, user_id: str) -> bool:
    """Si ya se llevó el premio."""
    return db.fila("SELECT 1 FROM compras WHERE com_id = ? AND user_id = ? AND articulo = ?",
                   (str(com_id), user_id, TITULO)) is not None


def cobrar(db, com_id, user_id: str, nickname: str | None, tema: Tema = MINECRAFT) -> bool:
    """Si ha hecho todos los pasos y aún no tenía el premio, se lo da. True si se lo ha dado ahora."""
    if not all(hecho for _, hecho in progreso(db, com_id, user_id, tema)):
        return False
    cursor = db.ejecutar("INSERT OR IGNORE INTO compras (com_id, user_id, articulo) VALUES (?, ?, ?)",
                         (str(com_id), user_id, TITULO))
    if cursor.rowcount != 1:
        return False
    db.pagar_esmeraldas(com_id, user_id, nickname, PREMIO)
    return True
