"""El prefijo de los comandos de cada comunidad (!config prefijo).

Si en una comunidad hay otro bot que también usa «!», los dos contestarían a lo mismo. Por eso
el staff puede cambiar el de Bigotes (por ejemplo a «.» o a «b!»), y entonces Bigotes solo hace
caso a ese.

Por dentro todo sigue con «!» (los textos, la ayuda, los ejemplos), y se cambia en dos sitios:
- a_interno(): el mensaje que llega con el prefijo de la comunidad pasa a «!» antes de leerlo;
  si llega con otro, no es un comando de Bigotes (es del otro bot).
- a_la_comunidad(): todo lo que escribe Bigotes cambia «!ayuda» por «.ayuda» antes de enviarlo.
"""

import re
import unicodedata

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
