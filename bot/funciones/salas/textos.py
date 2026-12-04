"""Sala de proyección: !proyectar, !poner, !cola, !quitar, !siguiente, !pausa y !reanudar."""

from bot.dibujo.estilo import VIÑETA, bloque, centrado, cierre, encabezado, seccion
from bot.textos.base import P

#avisos cortos: una frase, como el resto de Bigotes
SALAS_APAGADAS = f"La sala de proyección está apagada en esta comunidad. El staff la enciende con {P}config salas si."
SALAS_SIN_CONEXION = "Ahora mismo no puedo abrir salas. Prueba en un rato."
SALA_YA_ABIERTA = f"La sala ya está abierta. Pon vídeos con {P}poner, o mira la cola con {P}cola."
SALA_NO_ABIERTA = f"No hay sala abierta en este chat. Ábrela con {P}proyectar o pon un vídeo con {P}poner."
SALA_CERRAR_NO = "Solo quien abrió la sala o el staff pueden cerrarla."
SALA_NO_ANFITRION = ("Para abrir la sala tengo que ser anfitrión o coanfitrión de este chat. Pídeselo a quien "
                     "lo creó (en los ajustes del chat) y vuelve a probar.")
PONER_USO = f"Así: {P}poner y el nombre de una canción o vídeo, o su enlace de YouTube."
PONER_BUSCANDO_NADA = "No encontré nada en YouTube con eso. Prueba con otras palabras o con el enlace."
PONER_COLA_LLENA = "La cola está llena. Espera a que suenen algunos vídeos."
SALTAR_NADA = f"No hay más vídeos en la cola: sigue el que suena. Añade otro con {P}poner."
PAUSA_NADA = "No hay nada sonando que pausar."
REANUDAR_NADA = "No hay nada en pausa."
QUITAR_USO = f"Así: {P}quitar y el número del vídeo en {P}cola (por ejemplo {P}quitar 2)."
QUITAR_NO_EXISTE = f"No hay ningún vídeo con ese número en la cola. Míralos con {P}cola."
QUITAR_NO_ES_TUYO = "Solo quien puso ese vídeo o el staff pueden quitarlo."

#lo que pasa en la sala, con la estética de Bigotes
SALA_ABIERTA = bloque(
    encabezado("Sala de proyección", "abierta en este chat"),
    centrado("Entra desde el chat para verla"),
    "",
    seccion("Cómo se usa"),
    f"{VIÑETA} {P}poner y una canción o enlace",
    f"{VIÑETA} {P}cola para ver lo que viene",
    f"{VIÑETA} {P}siguiente, {P}pausa y {P}reanudar",
    "",
    "[I]Ojo: AltAmino tiene rotas las transmisiones de las salas, así que el vídeo puede quedarse "
    "cargando. La lista sí se ve; ábrelo desde ahí en YouTube mientras lo arreglan.",
    "",
    cierre("¡que empiece la función!"),
)
PONER_YA = bloque(
    encabezado("Ahora suena"),
    "[B]{titulo}",
    "",
    centrado(f"Añade más con {P}poner"),
    cierre("¡a disfrutar!"),
)
PONER_EN_COLA = bloque(
    seccion("Añadido a la cola"),
    "[B]{titulo}",
    "[I]Tiene {delante} delante",
)
SALTAR_OK = bloque(
    encabezado("Siguiente"),
    "[B]{titulo}",
)
#cuando acaba un vídeo y Bigotes pone el siguiente solo
SIGUIENTE_SOLO = bloque(
    encabezado("Ahora suena", "el siguiente de la cola"),
    "[B]{titulo}",
)
PAUSA_OK = bloque(
    encabezado("En pausa"),
    centrado(f"Sigue con {P}reanudar"),
)
REANUDAR_OK = cierre("¡seguimos!")
QUITAR_OK = bloque(
    seccion("Quitado de la cola"),
    "[I]{titulo}",
)
SALA_CERRADA = bloque(
    encabezado("Sala cerrada"),
    centrado("¡Gracias por venir!"),
    cierre("¡hasta la próxima función!"),
)
SALA_CERRADA_INACTIVA = bloque(
    encabezado("Sala cerrada", "no sonaba nada"),
    centrado(f"Vuelve a abrirla cuando quieras con {P}poner"),
    cierre(),
)
SALA_CERRADA_PAUSA = bloque(
    encabezado("Sala cerrada", "llevaba mucho rato en pausa"),
    centrado(f"Vuelve a abrirla cuando quieras con {P}poner"),
    cierre(),
)


def cola_sala(actual: str | None, en_pausa: bool, siguientes: list[str]) -> str:
    """La cola de la sala: lo que suena y lo que viene."""
    if actual is None:
        return f"La cola está vacía. Pon un vídeo con {P}poner."
    partes = [
        encabezado("Sala de proyección", "en pausa" if en_pausa else "sonando ahora"),
        "[B]" + actual,
    ]
    if siguientes:
        partes += ["", seccion("Después")]
        partes += [f"{VIÑETA} {numero}. {titulo}" for numero, titulo in enumerate(siguientes, start=1)]
        partes += ["", centrado(f"{P}quitar y el número lo quita")]
    else:
        partes += ["", centrado(f"Nada más en la cola. Añade con {P}poner")]
    return bloque(*partes)
