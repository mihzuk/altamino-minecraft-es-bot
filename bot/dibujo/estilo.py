"""Piezas de estilo para los mensajes, con los códigos de formato de Amino.

Cómo funciona el formato de Amino (y de AltAmino):
- Códigos: [C] centrado, [B] negrita, [I] cursiva, [U] subrayado, [S] tachado.
- Se combinan en un solo corchete y en cualquier orden: [CB] = [BC], [CBI], [CIU]...
- Van al PRINCIPIO de la línea y afectan a esa línea entera, hasta el salto de línea. Un
  código a mitad de línea se ve tal cual, como texto. No se puede poner en negrita una sola
  palabra: para destacar algo dentro de una frase se usan símbolos o versalitas (ᴀsí).
- Cada línea lleva su propio código: el formato no pasa a la siguiente. Una línea con solo
  "[C]" deja un hueco.
- Funciona en todos los sitios donde escribe Bigotes: mensajes de chat, comentarios del muro,
  la biografía del perfil, y también blogs y wikis.
- Las menciones necesitan marcas invisibles alrededor del nombre (ver mencion()).

Estilo de Bigotes (Minecraft, elegido por el dueño el 2026-12-01), TODO CENTRADO:
- Títulos en [CB] y versalitas entre picos: [CB]⛏ ʀᴇᴄᴏᴍᴘᴇɴꜱᴀ ᴅɪᴀʀɪᴀ ⛏
- Barras de bloques como separador: ▰▰▰▰▰▰▰▰▰▰▰▰ (y barras de progreso ▰▰▰▱▱ con barra()).
- Secciones subrayadas en [CU], viñetas ◆ y el cierre en cursiva con el gatito ᓚᘏᗢ.
- vestir() centra cualquier mensaje justo antes de enviarlo: las líneas sin código pasan a [C]
  y a los códigos sin C se les añade. Así hasta las respuestas de una línea salen centradas.
Nada de flechas ni píxeles. Los comandos se escriben siempre en letra normal, para que se
puedan copiar.
"""

import re
import unicodedata

#barra de bloques, el separador de todo
BARRA = "▰▰▰▰▰▰▰▰▰▰▰▰"
MARCO_ARRIBA = f"[C]{BARRA}"
MARCO_ABAJO = f"[C]{BARRA}"
SEPARADOR = f"[C]{BARRA}"
VIÑETA = "◆"
#el pico que rodea los títulos
PICO = "⛏"
#el gatito de Bigotes
GATO = "ᓚᘏᗢ"

#letras versalitas, la "fuente" típica de los blogs de Amino. Solo para títulos y etiquetas:
#los comandos se dejan en letra normal para que se puedan escribir
_VERSALITAS = str.maketrans(
    "abcdefghijklmnopqrstuvwxyz",
    "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ",
)

#reconoce los códigos de formato al principio de cada línea
_CODIGOS = re.compile(r"^\[[CBIUS]+\]", re.MULTILINE)
#lo que va entre llaves ({nombre}) se rellena después y no se toca
_HUECOS = re.compile(r"(\{[^}]*\})")


def versalitas(texto: str) -> str:
    def convertir(trozo: str) -> str:
        #quito las tildes porque las versalitas no las tienen (á -> a -> ᴀ)
        sin_tildes = "".join(
            c for c in unicodedata.normalize("NFD", trozo) if unicodedata.category(c) != "Mn"
        )
        return sin_tildes.lower().translate(_VERSALITAS)

    partes = _HUECOS.split(texto)
    return "".join(p if _HUECOS.fullmatch(p) else convertir(p) for p in partes)


def encabezado(titulo: str, subtitulo: str | None = None) -> str:
    """El título entre picos, con un subtítulo opcional en cursiva y la barra de bloques debajo."""
    lineas = [f"[CB]{PICO} {versalitas(titulo)} {PICO}"]
    if subtitulo:
        lineas.append(f"[CI]{subtitulo}")
    lineas.append(SEPARADOR)
    return "\n".join(lineas)


def seccion(texto: str) -> str:
    """El nombre de una parte del mensaje, centrado y subrayado."""
    return f"[CU]{texto}"


def centrado(texto: str) -> str:
    return f"[C]{texto}"


def cierre(texto: str = "¡miau!") -> str:
    return f"[CI]{GATO} {texto}"


def barra(valor: float, maximo: float, largo: int = 7) -> str:
    """Una barra de progreso de bloques: barra(5, 7) -> "▰▰▰▰▰▱▱"."""
    llenos = 0 if maximo <= 0 else round(max(0.0, min(1.0, valor / maximo)) * largo)
    return "▰" * llenos + "▱" * (largo - llenos)


def lista(filas: list[tuple[str, str]], etiquetas_versalitas: bool = False) -> str:
    """Una fila por elemento: ◆ nombre — descripción."""
    lineas = []
    for nombre, descripcion in filas:
        if etiquetas_versalitas:
            nombre = versalitas(nombre)
        lineas.append(f"[C]{VIÑETA} {nombre} — {descripcion}")
    return "\n".join(lineas)


#piezas del menú de ayuda
PUNTOS = SEPARADOR
VIÑETA_MENU = VIÑETA
CIERRE_MENU = f"[C]▰▰▰▰ {GATO} ▰▰▰▰"
LINEA_VACIA = "[C]"


def titulo_seccion(texto: str) -> str:
    """"Juegos" -> "[CB]⛏ ᴊᴜᴇɢᴏꜱ ⛏"."""
    return f"[CB]{PICO} {versalitas(texto)} {PICO}"


def fila_menu(comando: str, descripcion: str) -> str:
    return f"[C]{VIÑETA_MENU} {comando} ── {descripcion}"


def seccion_menu(titulo: str, filas: list[tuple[str, str]]) -> str:
    """Una sección del menú: título, línea de puntos y una fila por comando."""
    return "\n".join([titulo_seccion(titulo), PUNTOS, *(fila_menu(c, d) for c, d in filas)])


#AltAmino solo dibuja una mención como etiqueta si el nombre va entre estas marcas invisibles,
#igual que hace la app al etiquetar (si no, sale "@nombre" como texto normal y no avisa)
INICIO_MENCION = "\u200e\u200f"
FIN_MENCION = " \u200c\u202c\u202d"


def mencion(nombre: str) -> str:
    """"Steve" -> la mención de Steve, para enviarla junto con su ID en mentionUserIds."""
    return f"{INICIO_MENCION}@{nombre}{FIN_MENCION}"


def limpiar_nick(nick: str | None, largo: int = 30) -> str:
    """Un nick en una sola línea y sin pasarse de largo.

    Hay nicks con saltos de línea o muy largos que rompen el formato de los mensajes.
    """
    if not nick:
        return ""
    limpio = " ".join(nick.split())
    return limpio if len(limpio) <= largo else limpio[:largo].rstrip() + "…"


def bloque(*partes: str) -> str:
    """Une las partes de un mensaje, una debajo de otra."""
    return "\n".join(partes)


_CODIGO_LINEA = re.compile(r"^\[([CBIUS]+)\]")


def vestir(texto: str) -> str:
    """Centra todo el mensaje: cada línea sin código pasa a [C] y a los códigos sin C se les
    añade ([B] -> [CB]). Se aplica justo antes de enviar cualquier cosa."""
    lineas = []
    for linea in texto.split("\n"):
        codigo = _CODIGO_LINEA.match(linea)
        if codigo is None:
            lineas.append(f"[C]{linea}")
        elif "C" not in codigo.group(1):
            lineas.append(f"[C{codigo.group(1)}]{linea[codigo.end():]}")
        else:
            lineas.append(linea)
    return "\n".join(lineas)


def quitar_formato(texto: str) -> str:
    """Quita los códigos, por si el formato está desactivado en .env."""
    return _CODIGOS.sub("", texto)
