"""Voz de Bigotes: !voz y !voces."""

from bot.dibujo.estilo import VIÑETA, bloque, cierre, encabezado, seccion
from bot.funciones.voz.voces import POR_DEFECTO, VOCES
from bot.textos.base import P

VOZ_APAGADA = f"Mi voz está apagada en esta comunidad. El staff la enciende con {P}config voz si."
VOZ_USO = (f"Así: {P}voz y lo que quieres que diga (por ejemplo {P}voz hola a todos). Con otra voz: "
           f"{P}voz ardilla hola a todos. Mira las voces con {P}voces.")
VOZ_LARGO = "Eso es muy largo para una nota de voz: como mucho {maximo} letras."
VOZ_NO_LO_DIGO = "Eso no lo digo en voz alta: no quiero que me baneen. Prueba con otras palabras."
VOZ_ESPERA = "Aún tengo la garganta ocupada. Espera {segundos} segundos para otra nota de voz."
VOZ_LIMITE = "Hoy ya mandé {limite} notas de voz en esta comunidad. Mañana vuelvo a tener voz."
VOZ_FALLO = "Hoy me quedé afónico: no me sale la voz. Prueba en un rato."
VOZ_RESPALDO = "No pude mandar la nota de voz. Decía: «{texto}»"

VOCES_LISTA = bloque(
    encabezado("Mis voces", "notas de voz con lo que escribas"),
    seccion("Elige una"),
    *(f"{VIÑETA} {nombre} ── {voz.descripcion}" for nombre, voz in VOCES.items()),
    "",
    f"{P}voz hola suena con la mía ({POR_DEFECTO}). {P}voz ardilla hola, con la de ardilla.",
    cierre(),
)
