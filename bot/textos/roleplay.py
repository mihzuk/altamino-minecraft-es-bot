"""Roleplay, bloqueos y matrimonio."""

from bot.dibujo.estilo import (
    bloque,
    centrado,
    cierre,
    encabezado,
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
    return centrado(f"⛏ {frase} ⛏")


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
        "[CB]⛏ ᴘʀᴏᴘᴜᴇꜱᴛᴀ ᴅᴇ ᴍᴀᴛʀɪᴍᴏɴɪᴏ ⛏",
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
