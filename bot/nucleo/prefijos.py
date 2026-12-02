"""El prefijo de los comandos de cada comunidad (!config prefijo).

Si en una comunidad hay otro bot que también usa «!», los dos contestarían a lo mismo. Por eso
el staff puede cambiar el de Bigotes (por ejemplo a «.» o a «b!»), y entonces Bigotes solo hace
caso a ese. Si el staff nunca lo cambió, se busca una posible colisión cuando otra cuenta
responde a comandos recientes de dos personas distintas; entonces Bigotes pasa a «/».

Amino no identifica de forma fiable las cuentas de bot, así que la detección es una señal
prudente, no una certeza. Un prefijo cambiado manualmente nunca se reemplaza automáticamente.

Por dentro todo sigue con «!» (los textos, la ayuda, los ejemplos), y se cambia en dos sitios:
- a_interno(): el mensaje que llega con el prefijo de la comunidad pasa a «!» antes de leerlo;
  si llega con otro, no es un comando de Bigotes (es del otro bot).
- a_la_comunidad(): todo lo que escribe Bigotes cambia «!ayuda» por «.ayuda» antes de enviarlo.
"""

import re
import unicodedata
from dataclasses import dataclass

#el de siempre: con el que están escritos los textos
INTERNO = "!"
#los símbolos que pueden ser prefijo: los que casi nunca empiezan un mensaje normal. Nada de ¡ ¿
#(«¡Hola!» sería un comando), * (el roleplay: *suspira*), @ ni # (menciones y etiquetas)
SIMBOLOS = "!.?$&%+=/;~"
#un símbolo o una letra y un símbolo: «.» o «b!»
_VALIDO = re.compile(rf"[a-z]?[{re.escape(SIMBOLOS)}]")
#un comando en lo que escribe Bigotes: el «!» pegado a una palabra (también en negrita), pero no
#el de una exclamación («¡Hola!») ni uno dentro de un enlace
_COMANDO = re.compile(r"(?<![\w/.:!¡])!(?=\w)")

VENTANA_CHOQUE = 120
RESPUESTAS_PARA_CONFIRMAR = 2


@dataclass(frozen=True)
class _Invocacion:
    autor_id: str
    momento: float


class DetectorColision:
    """Busca respuestas repetidas de otra cuenta a comandos con el prefijo actual.

    Amino no marca las cuentas de bot. Por eso solo considera una colisión probable cuando la
    misma cuenta responde a comandos recientes de dos personas distintas.
    """

    def __init__(self) -> None:
        self._invocaciones: dict[tuple[str, str, str], _Invocacion] = {}
        self._respuestas: dict[tuple[str, str, str], dict[str, tuple[str, float]]] = {}

    def registrar(self, com_id, chat_id: str, message_id: str | None, autor_id: str,
                  contenido: str | None, prefijo: str, ahora: float) -> None:
        """Recuerda un comando reciente para poder reconocer si otra cuenta le responde."""
        if not message_id or a_interno(contenido, prefijo) is None:
            return
        com = str(com_id)
        chat = str(chat_id)
        self._limpiar(ahora)
        self._invocaciones[(com, chat, str(message_id))] = _Invocacion(autor_id, ahora)

    def respuesta_a_comando(self, com_id, chat_id: str, message_id: str | None, autor_id: str,
                            autor_bot_id: str, reply: dict | None, ahora: float) -> bool:
        """True cuando la misma cuenta responde a dos comandos recientes de otras personas."""
        if not message_id or not isinstance(reply, dict):
            return False
        self._limpiar(ahora)
        citado = reply.get("messageId")
        invocacion = self._invocaciones.get((str(com_id), str(chat_id), str(citado)))
        if invocacion is None or autor_id in (invocacion.autor_id, autor_bot_id):
            return False
        clave = (str(com_id), str(chat_id), autor_id)
        respuestas = self._respuestas.setdefault(clave, {})
        respuestas[str(citado)] = (invocacion.autor_id, ahora)
        autores = {autor for autor, _ in respuestas.values()}
        if len(autores) < RESPUESTAS_PARA_CONFIRMAR:
            return False
        self._respuestas.pop(clave, None)
        return True

    def _limpiar(self, ahora: float) -> None:
        self._invocaciones = {
            clave: invocacion for clave, invocacion in self._invocaciones.items()
            if ahora - invocacion.momento <= VENTANA_CHOQUE
        }
        for clave, respuestas in list(self._respuestas.items()):
            recientes = {id_mensaje: (autor, momento) for id_mensaje, (autor, momento) in respuestas.items()
                         if ahora - momento <= VENTANA_CHOQUE}
            if recientes:
                self._respuestas[clave] = recientes
            else:
                self._respuestas.pop(clave, None)


def siguiente(prefijo: str) -> str:
    """El prefijo automático de reserva, dando prioridad a opciones fáciles de escribir."""
    return next((candidato for candidato in ("/", ".", "?", "$", "&", "%", "+", "=", ";", "~")
                 if candidato != prefijo), ".")


def valido(valor: str) -> str | None:
    """El prefijo limpio si vale, o None."""
    valor = unicodedata.normalize("NFKC", valor.strip()).lower()
    return valor if _VALIDO.fullmatch(valor) else None


def a_interno(texto: str | None, prefijo: str) -> str | None:
    """El mensaje con «!» si empieza por el prefijo de la comunidad; None si no es un comando de
    Bigotes. Se compara normalizado: «！» de algunos teclados vale como «!»."""
    if not texto:
        return None
    inicio = unicodedata.normalize("NFKC", texto[:len(prefijo)]).lower()
    if inicio != prefijo:
        return None
    return INTERNO + texto[len(prefijo):]


def a_la_comunidad(texto: str, prefijo: str) -> str:
    """Lo que escribe Bigotes, con los comandos en el prefijo de la comunidad."""
    if prefijo == INTERNO:
        return texto
    return _COMANDO.sub(lambda _: prefijo, texto)
