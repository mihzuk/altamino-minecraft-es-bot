"""Colección de mobs: !explorar, !coleccion, !mob, !liberar, !intercambiar y !favorito."""

from bot.dibujo.estilo import VIÑETA, bloque, centrado, seccion
from bot.textos.base import P

ETIQUETA_FAVORITO = "Mob favorito"

#cómo ha ido la colección
PROGRESO = "Colección {tiene}/{total}"
MOB_NUEVO = "¡Nuevo en tu colección!"
MOB_REPETIDO = "Ya tienes {copias}"
BRILLO = " ✨ ¡Y es BRILLANTE!"
COLECCION_COMPLETA = ("\n[CB]¡Colección completa! Te llevas el título «Coleccionista de mobs» y el "
                      f"marco de coleccionista. Póntelos con {P}titulo y {P}marco.")


def hallazgo(nombre: str, lugar: str, mob: str, rareza: str, estado: str, dato: str, progreso: str,
             brillante: bool) -> str:
    return bloque(
        "[CB]୨ ᴇxᴘʟᴏʀᴀᴄɪᴏ́ɴ ୧",
        centrado(f"{nombre} explora {lugar} y se encuentra con..."),
        f"[CB]{mob}" + (" ✨" if brillante else ""),
        centrado(f"{rareza}{' · brillante' if brillante else ''} · {estado}"),
        f"[CI]{dato}",
        centrado(progreso),
    )


#el texto corto que va con la tarjeta
PIE_HALLAZGO = "{nombre} explora {lugar} y encuentra: {mob} ({rareza}){brillo}"

EXPLORAR_ESPERA = (f"Aún estás descansando de la última aventura. La próxima exploración gratis, en "
                   f"{{cuando}}. Si no quieres esperar: {P}explorar pagar ({{precio}} esmeraldas; hoy te "
                   f"quedan {{quedan}}).")
EXPLORAR_TOPE = "Ya has pagado {maximo} exploraciones hoy. Descansa, que los mobs no se van a ninguna parte."
EXPLORAR_POBRE = "Explorar sin esperar cuesta {precio} esmeraldas y tienes {tienes}. ¡Pásate por el !diario!"

COLECCION_VACIA = f"Aún no tienes ningún mob. ¡Sal a buscarlos con {P}explorar!"
COLECCION_VACIA_OTRO = "{nombre} aún no tiene ningún mob."
PIE_COLECCION = "[C]୨ ᴄᴏʟᴇᴄᴄɪᴏ́ɴ ୧\n[CI]{nombre}: {tiene} de {total} mobs"


def album(nombre: str, tiene: int, total: int, rarezas: list[tuple[str, list[tuple[str, int, bool]], int]]) -> str:
    """rarezas: (nombre de la rareza, [(mob, copias, si tiene brillante)], cuántos hay)."""
    partes = [seccion(f"Colección de {nombre}"), centrado(f"{tiene} de {total} mobs"), ""]
    for rareza, mobs, todos in rarezas:
        partes.append(f"[B]{rareza} ({len(mobs)}/{todos})")
        partes.append(", ".join(f"{m}{' ✨' if brillo else ''}{f' x{c}' if c > 1 else ''}" for m, c, brillo in mobs)
                      or "ninguno aún")
    return bloque(*partes)


MOB_FORMATO = f"¿Qué mob? Por ejemplo {P}mob creeper. Mira los tuyos con {P}coleccion."
MOB_TIENES = "Tienes {copias}"
MOB_NO_TIENES = "Aún no lo has encontrado"
MOB_VALOR = "Liberarlo da {valor} esmeraldas"
PIE_MOB = "[C]୨ {mob} ୧"


def ficha_mob(mob: str, rareza: str, lugar: str, dato: str, estado: str, valor: str) -> str:
    return bloque(
        seccion(mob),
        f"{VIÑETA} {rareza} · vive en {lugar}",
        f"{VIÑETA} {estado}",
        f"{VIÑETA} {valor}",
        f"[CI]{dato}",
    )


LIBERAR_FORMATO = f"Así: {P}liberar zombi, {P}liberar zombi 3 o {P}liberar zombi todos (los repetidos)."
LIBERAR_NO = "No tienes {mob} repetidos. Siempre te quedas uno, y los brillantes no se liberan."
LIBERAR_OK = "Liberas {cuantos} {mob} y te dan las gracias con {esmeraldas} esmeraldas. Ahora tienes {total}."

FAVORITO_FORMATO = f"Elige tu mob favorito con {P}favorito creeper: sale en tu {P}perfil. {P}favorito quitar lo quita."
FAVORITO_OK = "Hecho: {mob} es tu mob favorito y te acompaña en el perfil."
FAVORITO_QUITADO = "Hecho, ya no tienes mob favorito."
FAVORITO_NO_LO_TIENES = f"Aún no tienes {{mob}}. ¡Búscalo con {P}explorar!"

INTERCAMBIO_FORMATO = f"Así: {P}intercambiar @alguien creeper por enderman (tu creeper por su enderman)."
INTERCAMBIO_CONTIGO = "Cambiarte un mob a ti mismo... Bigotes no le ve la gracia."
INTERCAMBIO_BIGOTES = "Mis mobs no se cambian: los tengo para espantarlos."
INTERCAMBIO_NO_TIENES = "No tienes ningún {mob} para cambiar (los brillantes no se cambian)."
INTERCAMBIO_NO_TIENE = "{nombre} no tiene ningún {mob} para cambiar."
INTERCAMBIO_PROPUESTO = ("{de} le ofrece a {para} su {da} a cambio de su {pide}. "
                         f"Tienes {{minutos}} minutos para {P}aceptar o {P}rechazar.")
INTERCAMBIO_RECHAZADO = "{para} no quiere el cambio, {de}. ¡Otra vez será!"
INTERCAMBIO_YA_NO = "Uno de los dos ya no tiene su mob, así que el cambio no se puede hacer."
INTERCAMBIO_HECHO = "¡Trato hecho! {de} se lleva el {pide} y {para} el {da}."

#adivina el mob
ADIVINA_NOMBRE = "¿Quién es?"
ADIVINA_ETIQUETA = "Adivina el mob"
ADIVINA_DATO = "Vive en {lugar}. ¡Escribe su nombre en el chat!"
ADIVINA_ESTADO = "Escribe su nombre en el chat"
ADIVINA_INICIO = ("[CB]୨ ¿Qué mob es? ୧\n[C]Vive en {lugar}. El primero que escriba su nombre gana. "
                  "Tenéis {segundos} segundos y habrá pistas.")
ADIVINA_PISTA = "[C]Pista: {pista}"
ADIVINA_LETRAS = "es {rareza}, empieza por «{letra}» y tiene {letras} letras"
ADIVINA_ACIERTO = "[CB]¡{nombre} lo adivina! Era {mob}. +{premio} esmeraldas"
ADIVINA_FIN = "[C]¡Nadie lo ha adivinado! Era {mob}."
ADIVINA_YA = "Ya hay un mob por adivinar en este chat. ¡Escribe su nombre!"
ADIVINA_NO_DISPONIBLE = "Ahora mismo no puedo jugar a esto."
