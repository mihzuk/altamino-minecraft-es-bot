"""Sala de proyección: !proyectar, !poner, !cola, !quitar, !siguiente, !pausa y !reanudar."""

from bot.dibujo.estilo import VIÑETA, bloque, seccion
from bot.textos.base import P

SALAS_APAGADAS = f"La sala de proyección está apagada en esta comunidad. El staff la enciende con {P}config salas si."
SALAS_SIN_CONEXION = "Ahora mismo no puedo abrir salas. Prueba en un rato."
SALA_ABIERTA = (f"📽️ Abrí la sala de proyección. Entra desde el chat y pon vídeos con {P}poner y el nombre "
                "o el enlace de YouTube.")
SALA_YA_ABIERTA = f"La sala ya está abierta. Pon vídeos con {P}poner, o mira la cola con {P}cola."
SALA_NO_ABIERTA = f"No hay sala abierta en este chat. Ábrela con {P}proyectar o pon un vídeo con {P}poner."
SALA_CERRADA = "Cerré la sala de proyección. ¡Gracias por venir! ᓚᘏᗢ"
SALA_CERRAR_NO = "Solo quien abrió la sala o el staff pueden cerrarla."
PONER_USO = f"Así: {P}poner y el nombre de una canción o vídeo, o su enlace de YouTube."
PONER_BUSCANDO_NADA = "No encontré nada en YouTube con eso. Prueba con otras palabras o con el enlace."
PONER_COLA_LLENA = "La cola está llena. Espera a que suenen algunos vídeos."
PONER_YA = "▶️ Suena: {titulo}"
PONER_EN_COLA = "Añadido a la cola: {titulo} (tiene {delante} delante)."
SALTAR_NADA = f"No hay más vídeos en la cola. Añade uno con {P}poner."
SALTAR_OK = "⏭️ Siguiente: {titulo}"
PAUSA_OK = f"⏸️ En pausa. Sigue con {P}reanudar."
PAUSA_NADA = "No hay nada sonando que pausar."
REANUDAR_OK = "▶️ Seguimos."
REANUDAR_NADA = "No hay nada en pausa."
SIGUIENTE_SOLO = "▶️ Ahora suena: {titulo}"
QUITAR_USO = f"Así: {P}quitar y el número del vídeo en {P}cola (por ejemplo {P}quitar 2)."
QUITAR_NO_EXISTE = f"No hay ningún vídeo con ese número en la cola. Míralos con {P}cola."
QUITAR_NO_ES_TUYO = "Solo quien puso ese vídeo o el staff pueden quitarlo."
QUITAR_OK = "Quitado de la cola: {titulo}"
SALA_CERRADA_INACTIVA = f"📽️ Cerré la sala porque no sonaba nada. Vuelve a abrirla cuando quieras con {P}poner. ᓚᘏᗢ"
SALA_CERRADA_PAUSA = f"📽️ Cerré la sala porque llevaba mucho rato en pausa. Vuelve a abrirla con {P}poner. ᓚᘏᗢ"


def cola_sala(actual: str | None, en_pausa: bool, siguientes: list[str]) -> str:
    """La cola de la sala: lo que suena y lo que viene."""
    if actual is None:
        return f"La cola está vacía. Pon un vídeo con {P}poner."
    filas = [f"{'⏸️' if en_pausa else '▶️'} {actual}"]
    filas += [f"{VIÑETA} {numero}. {titulo}" for numero, titulo in enumerate(siguientes, start=1)]
    if not siguientes:
        filas.append(f"Nada más en la cola. Añade con {P}poner.")
    return bloque(seccion("Sala de proyección"), "\n".join(filas))
