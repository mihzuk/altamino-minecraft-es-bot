"""Publicaciones de Bigotes: !publicaciones y el aviso de contenido repetido."""

from bot.dibujo.estilo import VIÑETA, bloque, cierre, encabezado, seccion
from bot.funciones.publicaciones.tipos import BLOG_COMANDOS, OTRA, PRESENTACION
from bot.textos.base import P

NOMBRES_PUBLICACION = {
    PRESENTACION: "mi presentación",
    BLOG_COMANDOS: "mi blog de comandos",
    OTRA: "blog",
}

PUBLICACIONES_USO = (f"Así: {P}publicaciones enseña lo que he publicado aquí y {P}publicaciones borrar 2 "
                     "borra la segunda de la lista.")
PUBLICACIONES_SIN_CONEXION = "Ahora mismo no puedo mirar mis publicaciones en la comunidad."
PUBLICACIONES_ERROR = "AltAmino no me deja ver mis publicaciones ahora. Prueba en un rato."
PUBLICACIONES_NINGUNA = "Aún no he publicado nada en esta comunidad. Mi feed está tan limpio como mi pelaje."
PUBLICACION_NO_EXISTE = f"No tengo una publicación con ese número. Mira la lista con {P}publicaciones."
PUBLICACION_CONFIRMAR = (
    "Voy a borrar «{titulo}» ({tipo}). Borrar no tiene vuelta atrás: si de verdad quieres, escribe "
    f"{P}publicaciones borrar {{numero}} confirmar"
)
PUBLICACION_BORRADA = "Listo, borré «{titulo}». Ya no está en el feed."
PUBLICACION_BORRADA_PRESENTACION = (
    f"Listo, borré mi presentación. Si quieres que me presente otra vez, prepárala con {P}presentacion preparar."
)
PUBLICACION_BORRADA_BLOG_COMANDOS = (
    "Listo, borré mi blog de comandos. Ojo: si sigue encendido, lo vuelvo a publicar en un rato. "
    f"Para que no vuelva, apágalo con {P}config blog-bigotes no."
)
PUBLICACION_NO_BORRADA = "No pude borrar esa publicación. Prueba en un rato."
PUBLICACION_REPETIDA = (
    "Eso ya lo tengo publicado: «{titulo}». No publico lo mismo dos veces, que llena el feed. {enlace}"
)


def lista_publicaciones(filas: list[tuple[str, str, str]]) -> str:
    """filas: (título, nombre del tipo, enlace), de la más nueva a la más antigua."""
    return bloque(
        encabezado("Mis publicaciones", "lo que he publicado en esta comunidad"),
        seccion("De la más nueva a la más antigua"),
        *(f"{VIÑETA} {numero}. {titulo} ({tipo}) {enlace}"
          for numero, (titulo, tipo, enlace) in enumerate(filas, start=1)),
        "",
        f"{P}publicaciones borrar y el número la borra (te pido confirmación antes).",
        cierre(),
    )
