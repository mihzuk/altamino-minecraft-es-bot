"""Lo que cada miembro lleva puesto en su perfil: título, mascota, fondo, marco, insignias y
mob favorito.

- Lo que se tiene: lo comprado (o ganado) está en la tabla compras; lo gratis lo tiene todo el
  mundo. El catálogo es la TIENDA de reglas_economia.py.
- Lo que se lleva puesto: la tabla equipado, una fila por ranura.
- Las insignias son los logros conseguidos (bot/datos/logros.json). Se eligen hasta 3; si no se
  elige ninguna, se ven las 3 últimas que se consiguieron.
"""

from dataclasses import dataclass, replace

from bot.funciones.comunidad import logros
from bot.funciones.economia import reglas_economia
from bot.funciones.economia.reglas_economia import TIENDA

#las ranuras que se llenan con cosas de la tienda (igual que Articulo.tipo)
TIPOS_TIENDA = ("titulo", "mascota", "fondo", "marco")
MAX_INSIGNIAS = 3
_INSIGNIAS = tuple(f"insignia{i}" for i in range(1, MAX_INSIGNIAS + 1))
RANURAS = (*TIPOS_TIENDA, "favorito", *_INSIGNIAS)


@dataclass(frozen=True)
class Apariencia:
    titulo: str | None = None
    mascota: str | None = None
    #clave de la tienda (fondo_nether...); None: el fondo de su perfil de AltAmino
    fondo: str | None = None
    marco: str | None = None
    #el mob favorito de su colección
    favorito: str | None = None
    #las que eligió; vacío si no eligió ninguna
    insignias: tuple[str, ...] = ()

    def con(self, articulo: str) -> "Apariencia":
        """La misma apariencia llevando otra cosa de la tienda (para !vistazo)."""
        #el campo depende del artículo (fondo, marco...): mypy no puede comprobarlo
        return replace(self, **{TIENDA[articulo].tipo: articulo})  # type: ignore[arg-type]


def de(db, com_id, user_id: str) -> Apariencia:
    filas = db.filas("SELECT ranura, clave FROM equipado WHERE com_id = ? AND user_id = ?",
                     (str(com_id), user_id))
    puesto = {f["ranura"]: f["clave"] for f in filas}
    insignias = tuple(puesto[r] for r in _INSIGNIAS if r in puesto)
    #si algo dejó de existir en el catálogo, no se lleva
    return Apariencia(
        **{tipo: puesto.get(tipo) if puesto.get(tipo) in TIENDA else None for tipo in TIPOS_TIENDA},
        favorito=puesto.get("favorito"),
        insignias=insignias,
    )


def poner(db, com_id, user_id: str, ranura: str, clave: str | None) -> None:
    """Pone algo en una ranura, o la vacía con None. No comprueba si lo tiene: eso es antes."""
    if ranura not in RANURAS:
        raise ValueError(f"ranura no válida: {ranura}")
    if clave is None:
        db.ejecutar("DELETE FROM equipado WHERE com_id = ? AND user_id = ? AND ranura = ?",
                    (str(com_id), user_id, ranura))
        return
    db.ejecutar(
        "INSERT INTO equipado (com_id, user_id, ranura, clave) VALUES (?, ?, ?, ?) "
        "ON CONFLICT (com_id, user_id, ranura) DO UPDATE SET clave = excluded.clave",
        (str(com_id), user_id, ranura, clave),
    )


def tiene(db, com_id, user_id: str, clave: str) -> bool:
    articulo = TIENDA.get(clave)
    return articulo is not None and (articulo.gratis or clave in db.compras(com_id, user_id))


def suyos(db, com_id, user_id: str, tipo: str) -> list[str]:
    """Las cosas de ese tipo que tiene, en el orden de la tienda."""
    compradas = db.compras(com_id, user_id)
    return [clave for clave, a in TIENDA.items() if a.tipo == tipo and (a.gratis or clave in compradas)]


def buscar_suyo(db, com_id, user_id: str, tipo: str, texto: str, tema=None) -> str | None:
    """La clave de algo de ese tipo que tiene, por su nombre (también como se dice en el tema de
    la comunidad) o su clave. None si no lo tiene."""
    clave = reglas_economia.buscar(TIENDA, texto, tipo, tema)
    return clave if clave is not None and tiene(db, com_id, user_id, clave) else None


# ---------- insignias ----------

def insignias_visibles(db, com_id, user_id: str, apariencia: Apariencia) -> list[logros.Logro]:
    """Las insignias que se ven en su perfil: las que eligió (si aún las tiene) o, si no eligió
    ninguna, las últimas que consiguió."""
    por_clave = {logro.clave: logro for logro in logros.catalogo()}
    if apariencia.insignias:
        tiene_ya = logros.conseguidos(db, com_id, user_id)
        return [por_clave[c] for c in apariencia.insignias if c in tiene_ya and c in por_clave]
    recientes = logros.recientes(db, com_id, user_id, MAX_INSIGNIAS)
    return [por_clave[c] for c in recientes if c in por_clave]


def elegir_insignias(db, com_id, user_id: str, textos: list[str], tema=None) -> list[logros.Logro] | None:
    """Pone las insignias que se ven en su perfil (hasta 3, por nombre o clave del logro).

    Con una lista vacía vuelve a las automáticas. None si alguna no es un logro suyo."""
    elegidas: list[logros.Logro] = []
    tiene_ya = logros.conseguidos(db, com_id, user_id)
    for texto in textos[:MAX_INSIGNIAS]:
        logro = logros.buscar(texto, tema)
        if logro is None or logro.clave not in tiene_ya:
            return None
        if logro not in elegidas:
            elegidas.append(logro)
    for i, ranura in enumerate(_INSIGNIAS):
        poner(db, com_id, user_id, ranura, elegidas[i].clave if i < len(elegidas) else None)
    return elegidas
