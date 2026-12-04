"""Roleplay, bloqueos, matrimonio, el modo rol y las fichas de rol."""

from bot.dibujo.estilo import (
    VIÑETA,
    bloque,
    centrado,
    cierre,
    encabezado,
    lista,
    mencion,
)
from bot.textos.base import P

#roleplay
ROLEPLAY_FORMATO = f"Menciona a alguien: {P}{{comando}} @alguien"
ROLEPLAY_A_TI_MISMO = "Hacerte eso a ti mismo es raro hasta para un gato. Menciona a otra persona."
ROLEPLAY_BLOQUEADO = "Esa persona prefiere que no. Bigotes respeta sus deseos."
BLOQUEAR_FORMATO = f"Menciona a quien quieres bloquear: {P}bloquear @alguien"
BLOQUEAR_OK = (f"Hecho: {{nombre}} ya no puede usar el roleplay contigo. Para quitarlo: "
               f"{P}desbloquear @{{nombre}}")
DESBLOQUEAR_FORMATO = f"Menciona a quien quieres desbloquear: {P}desbloquear @alguien"
DESBLOQUEAR_OK = "Hecho: {nombre} ya puede volver a usar el roleplay contigo."
DESBLOQUEAR_NO = "No tenías bloqueado a {nombre}."


def roleplay(frase: str) -> str:
    return centrado(f"୨ {frase} ୧")


#matrimonio
CASARSE_FORMATO = f"¿Con quién te quieres casar? Menciónalo: {P}casarse @alguien"
CASARSE_MISMO = "Quererse a uno mismo está muy bien, pero para casarse hacen falta dos."
CASARSE_BIGOTES = "Me halagas, pero estoy casado con mi trabajo: vigilar la comunidad. ¡Miau!"
CASARSE_YA_CASADO = f"Ya estás casado/a. Si quieres separarte: {P}divorcio"
CASARSE_OTRO_CASADO = "{nombre} ya está casado/a con otra persona."
CASARSE_LLEGO_TARDE = "Demasiado tarde: uno de los dos ya se ha casado con otra persona."
#!aceptar o !rechazar sin nada pendiente (ni boda ni intercambio)
NADA_PENDIENTE = "No tienes nada que aceptar: ni propuestas de matrimonio ni intercambios (o ya caducaron)."
RECHAZO = "{para} ha rechazado la propuesta de {de}. Bigotes le trae un pescado para consolarle."
DIVORCIO_NO = "No estás casado/a con nadie."
DIVORCIO_OK = "Hecho. Ya no estás casado/a con {pareja}. Bigotes se queda con el gato."


def propuesta(de: str, para: str) -> str:
    return bloque(
        "[CB]୨ ᴘʀᴏᴘᴜᴇꜱᴛᴀ ᴅᴇ ᴍᴀᴛʀɪᴍᴏɴɪᴏ ୧",
        centrado(f"{mencion(para)}, {de} se arrodilla con un anillo de diamante"),
        centrado(f"Tienes 5 minutos para escribir {P}aceptar o {P}rechazar"),
    )


def boda(de: str, para: str) -> str:
    return bloque(
        encabezado("¡Vivan los novios!", f"{de} y {para}"),
        "",
        centrado(f"{mencion(de)}, ¡{para} ha dicho que sí!"),
        centrado("Bigotes lanza pétalos de amapola y se come el pastel"),
        cierre(),
    )


#!rol y !narrar: el modo rol de AltAmino (cada miembro habla como su personaje) y el narrador
ROL_SIN_CONEXION = "Ahora mismo no llego a AltAmino. Prueba en un rato."
ROL_FORMATO = f"Así: {P}rol activar o {P}rol desactivar (en el chat donde quieras el modo rol)."
ROL_ACTIVADO = ("[C]✦ Modo rol encendido ✦\n"
                "Cada uno puede hablar como su personaje: se crean en el perfil, en «Personajes». "
                "Yo pongo la voz del narrador.")
ROL_DESACTIVADO = "Modo rol apagado. Volvemos a ser nosotros mismos (yo, un gato)."
ROL_NO_ANFITRION = ("AltAmino no me deja: para cambiar el modo rol tengo que ser el anfitrión de este chat. "
                    "Puedes encenderlo tú desde los ajustes del chat.")
NARRAR_FORMATO = f"Dime qué narro: {P}narrar La tormenta llegó al pueblo..."
NARRAR_ERROR = ("No pude narrar aquí. AltAmino solo deja hablar como personaje en los privados y en los "
                f"chats con el modo rol encendido ({P}rol activar).")
#el personaje que pone Bigotes para narrar
NARRADOR = "Narrador"
NARRADOR_BIO = "La voz que cuenta la historia. La pone Bigotes, el gato de la comunidad."


#!ficha: las fichas de rol de cada miembro
FICHA_FORMATO = (f"Así: {P}ficha nueva Lord Bigotes, {P}ficha editar Lord Bigotes | Raza: gato | Edad: 3 "
                 f"(o un dato por línea; «Edad:» sin nada lo quita), {P}ficha Lord Bigotes para verla, "
                 f"{P}ficha @alguien para ver las de otro y {P}ficha borrar Lord Bigotes.")
FICHA_NO_EXISTE = "No encuentro ninguna ficha con ese nombre en la comunidad."
FICHA_NO_ES_TUYA = f"No tienes ninguna ficha con ese nombre. Las tuyas salen con {P}ficha."
FICHA_LARGA = "Ese nombre es muy largo: como mucho {maximo} letras."
FICHA_LLENAS = f"Ya tienes {{maximo}} fichas. Borra una con {P}ficha borrar y el nombre para hacer sitio."
FICHA_REPETIDA = "Ya tienes una ficha con ese nombre."
FICHA_CAMPOS_MAL = f"Cada dato va con dos puntos: {P}ficha editar Lord Bigotes | Raza: gato | Edad: 3"
FICHA_BORRADA = "Ficha de {nombre} borrada. Que descanse en paz (en la historia, digo)."


def ficha_creada(nombre: str) -> str:
    return f"¡{nombre} ya tiene ficha! Ahora ponle datos: {P}ficha editar {nombre} | Raza: ... | Edad: ..."


def ficha(nombre: str, dueno: str, campos: list[tuple[str, str]]) -> str:
    """Una ficha entera: el nombre, de quién es y sus datos."""
    datos = lista(campos) if campos else f"[C][I]Aún sin datos. {P}ficha editar {nombre} | Raza: gato"
    return bloque(encabezado(nombre, f"personaje de {dueno}"), datos)


def fichas_de(dueno: str, nombres: list[str], propias: bool) -> str:
    if not nombres:
        return (f"Aún no tienes fichas de rol. {FICHA_FORMATO}" if propias
                else f"{dueno} aún no tiene fichas de rol.")
    return bloque(encabezado("Fichas de rol", f"de {dueno}"),
                  *(f"[C]{VIÑETA} {n}" for n in nombres),
                  f"[C][I]Para ver una: {P}ficha y el nombre.")
