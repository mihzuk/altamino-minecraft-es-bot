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

Estilo de Bigotes: una MEZCLA de blog de Amino y Minecraft (elegida por el dueño el
2026-12-01), TODO CENTRADO y CORTO:
- Títulos de blog en [CB] y versalitas entre ୨ ୧: [CB]୨ ʀᴇᴄᴏᴍᴘᴇɴꜱᴀ ᴅɪᴀʀɪᴀ ୧
- Separador de puntos de blog con bloques de Minecraft en medio: · · · ▰▰▰▰ · · ·
- Secciones subrayadas en [CU], viñetas ◆, barras de progreso ▰▰▰▱▱ (barra()) y el cierre en
  cursiva con el gatito ᓚᘏᗢ.
- vestir() se aplica justo antes de enviar cualquier cosa: lo centra todo, quita los huecos que
  sobran y destaca dentro de las frases los 「!comandos」 y los números en 𝐧𝐞𝐠𝐫𝐢𝐭𝐚.
- partir() corta los mensajes que no caben en la pantalla del móvil (para que Amino no los
  esconda con "…ver todo") en varios, por secciones.
Nada de flechas ni píxeles. Los comandos se escriben en letra normal (el 「」 lo pone vestir),
para que se puedan escribir igual.
"""

import re
import unicodedata

#separador: puntos de blog de Amino con bloques de Minecraft en medio
BARRA = "· · · ▰▰▰▰ · · ·"
MARCO_ARRIBA = f"[C]{BARRA}"
MARCO_ABAJO = f"[C]{BARRA}"
SEPARADOR = f"[C]{BARRA}"
#entre párrafo y párrafo de un blog: más suave que la barra, que marca las secciones. Cada tema
#puede poner el suyo («separador» en su tema.json)
SEPARADOR_PARRAFO = "[C]· ˚ ✦ ˚ ·"
VIÑETA = "◆"
#lo que rodea los títulos, como en los blogs de Amino
ABRE, CIERRA = "୨", "୧"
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
        #quito las tildes porque las versalitas no las tienen (á -> a -> ᴀ); la ñ no, que es una
        #letra: sin ella «años» se leería «anos»
        sin_tildes = "".join(
            letra if letra == "ñ" else
            "".join(c for c in unicodedata.normalize("NFD", letra) if unicodedata.category(c) != "Mn")
            for letra in unicodedata.normalize("NFC", trozo.lower())
        )
        return sin_tildes.translate(_VERSALITAS)

    partes = _HUECOS.split(texto)
    return "".join(p if _HUECOS.fullmatch(p) else convertir(p) for p in partes)


def encabezado(titulo: str, subtitulo: str | None = None) -> str:
    """El título entre ୨ ୧, con un subtítulo opcional en cursiva y el separador debajo."""
    lineas = [f"[CB]{ABRE} {versalitas(titulo)} {CIERRA}"]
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
CIERRE_MENU = f"[C]· · · {ABRE} {GATO} {CIERRA} · · ·"
LINEA_VACIA = "[C]"


def titulo_seccion(texto: str) -> str:
    """"Juegos" -> "[CB]୨ ᴊᴜᴇɢᴏꜱ ୧"."""
    return f"[CB]{ABRE} {versalitas(texto)} {CIERRA}"


#letras y números en negrita Unicode (sin serifa): para que los comandos se vean en la ayuda.
#Bigotes los entiende igual si alguien los copia así (comandos.separar los normaliza)
_NEGRITA_LETRAS = str.maketrans(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    "𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵",
)


def negrita(texto: str) -> str:
    """"diario" -> "𝗱𝗶𝗮𝗿𝗶𝗼". Las letras con tilde y los signos se quedan como están."""
    return texto.translate(_NEGRITA_LETRAS)


def fila_menu(comando: str, descripcion: str) -> str:
    """Una fila del menú: el comando en negrita (solo su nombre: "!desafio aquí" -> "!𝗱𝗲𝘀𝗮𝗳𝗶𝗼 aquí")."""
    nombre, _, resto = comando.partition(" ")
    destacado = nombre[:1] + negrita(nombre[1:]) if nombre.startswith("!") else negrita(nombre)
    return f"[C]{VIÑETA_MENU} {destacado}{' ' + resto if resto else ''} ── {descripcion}"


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

#lo que se destaca dentro de una frase (Amino solo pone en negrita líneas enteras): los
#comandos y los números, en la misma negrita Unicode que la ayuda (!𝗱𝗶𝗮𝗿𝗶𝗼, 𝟭𝟮𝟬). Se escriben
#igual: Bigotes los entiende aunque alguien los copie así (comandos.separar los normaliza).
#Los números pegados a ":", "/", "." o letras (horas, fechas, enlaces, IP) se quedan como están
_COMANDO = re.compile(r"(?<![\w/.])!([a-z0-9][\w-]*)", re.IGNORECASE)
_NUMERO = re.compile(r"(?<![\w.,:/@!-])(\d+(?:[.,]\d+)*)(?![\w.:/%-]?\w)")
_ENLACE = re.compile(r"(?:https?://|www\.|ndc://)\S+", re.IGNORECASE)

#ancho de una línea en el móvil (en letras) y cuántas líneas caben antes de que Amino corte el
#mensaje con "…ver todo"
ANCHO_MOVIL = 32
LINEAS_MAXIMAS = 18


def destacar(linea: str) -> str:
    """Los !comandos y los números en negrita dentro de la línea (sin tocar los enlaces)."""
    partes = []
    ultimo = 0
    for enlace in _ENLACE.finditer(linea):
        partes.append(_destacar_trozo(linea[ultimo:enlace.start()]))
        partes.append(enlace.group(0))
        ultimo = enlace.end()
    partes.append(_destacar_trozo(linea[ultimo:]))
    return "".join(partes)


def _destacar_trozo(trozo: str) -> str:
    #primero los números del texto suelto, y luego los comandos (con sus números dentro)
    partes = []
    ultimo = 0
    for comando in _COMANDO.finditer(trozo):
        partes.append(_NUMERO.sub(lambda m: negrita(m.group(1)), trozo[ultimo:comando.start()]))
        partes.append("!" + negrita(comando.group(1)))
        ultimo = comando.end()
    partes.append(_NUMERO.sub(lambda m: negrita(m.group(1)), trozo[ultimo:]))
    return "".join(partes)


#cuántas líneas del principio de un mensaje se miran para etiquetar a quien se nombra (en un
#ranking largo no se etiqueta a nadie de la lista)
LINEAS_PARA_ETIQUETAR = 3


def etiquetar(texto: str, nombre: str) -> str | None:
    """Convierte la primera vez que sale el nombre (como palabra entera, en las primeras líneas)
    en una mención de verdad. None si no sale o ya estaba mencionado."""
    if not nombre or f"@{nombre}" in texto:
        return None
    lineas = texto.split("\n")
    patron = re.compile(rf"(?<![\w@]){re.escape(nombre)}(?!\w)")
    for i, linea in enumerate(lineas[:LINEAS_PARA_ETIQUETAR]):
        if patron.search(linea):
            lineas[i] = patron.sub(lambda _: mencion(nombre), linea, count=1)
            return "\n".join(lineas)
    return None


def es_separador(linea: str) -> bool:
    """Una línea que solo es adorno: el separador (· · · ▰▰▰▰ · · ·) o una barra de bloques."""
    limpia = _CODIGOS.sub("", linea).replace(" ", "")
    return bool(limpia) and set(limpia) <= set("·▰▱")


def compactar(lineas: list[str]) -> list[str]:
    """Quita los huecos que sobran: al principio y al final, los repetidos y los que van pegados
    a una barra (la barra ya separa)."""
    def vacia(linea: str) -> bool:
        return _CODIGOS.sub("", linea).strip() == ""

    salida: list[str] = []
    for linea in lineas:
        if vacia(linea) and (not salida or vacia(salida[-1]) or es_separador(salida[-1])):
            continue
        if es_separador(linea) and salida and vacia(salida[-1]):
            salida.pop()
        salida.append(linea)
    while salida and vacia(salida[-1]):
        salida.pop()
    return salida


def vestir(texto: str, destacando: bool = True) -> str:
    """Centra todo el mensaje: cada línea sin código pasa a [C] y a los códigos sin C se les
    añade ([B] -> [CB]). Además quita los huecos que sobran y, si destacando, enmarca los
    comandos y pone los números en negrita. Se aplica justo antes de enviar cualquier cosa."""
    lineas = []
    for linea in compactar(texto.split("\n")):
        codigo = _CODIGO_LINEA.match(linea)
        resto = linea[codigo.end():] if codigo else linea
        if destacando:
            resto = destacar(resto)
        letras = codigo.group(1) if codigo else ""
        if "C" not in letras:
            letras = "C" + letras
        lineas.append(f"[{letras}]{resto}")
    return "\n".join(lineas)


def lineas_en_pantalla(linea: str) -> int:
    """Cuántas líneas ocupa en el móvil (las largas se parten en varias)."""
    largo = len(_CODIGOS.sub("", linea))
    return max(1, -(-largo // ANCHO_MOVIL))


def partir(texto: str, maximo: int = LINEAS_MAXIMAS) -> list[str]:
    """Parte un mensaje demasiado largo en varios, para que Amino no lo corte con "…ver todo".
    Corta por las barras y los huecos (entre secciones); si una sección sola no cabe, por
    líneas. maximo 0: no se parte."""
    lineas = texto.split("\n")
    if maximo <= 0 or sum(lineas_en_pantalla(linea) for linea in lineas) <= maximo:
        return [texto]
    #primero en secciones: cada separador o hueco cierra una, y cada apartado subrayado ([CU])
    #empieza otra
    secciones: list[list[str]] = [[]]
    for linea in lineas:
        codigo = _CODIGO_LINEA.match(linea)
        if codigo and "U" in codigo.group(1) and secciones[-1]:
            secciones.append([])
        secciones[-1].append(linea)
        if _CODIGOS.sub("", linea).strip() == "" or es_separador(linea):
            secciones.append([])
    mensajes: list[list[str]] = [[]]
    for seccion_ in (s for s in secciones if s):
        alto = sum(lineas_en_pantalla(linea) for linea in seccion_)
        ocupado = sum(lineas_en_pantalla(linea) for linea in mensajes[-1])
        #si no cabe la sección entera, va a un mensaje nuevo; salvo que el actual sea casi solo
        #un título: entonces se rellena línea a línea (un título nunca va solo)
        if mensajes[-1] and ocupado + alto > maximo and ocupado > maximo // 3:
            mensajes.append([])
        for linea in seccion_:
            ocupado = sum(lineas_en_pantalla(x) for x in mensajes[-1])
            if mensajes[-1] and ocupado + lineas_en_pantalla(linea) > maximo:
                mensajes.append([])
            mensajes[-1].append(linea)
    resultado = []
    for mensaje in mensajes:
        limpio = compactar(mensaje)
        #un separador al final de un trozo sobra (el siguiente mensaje ya separa)
        while len(limpio) > 1 and es_separador(limpio[-1]):
            limpio.pop()
        if limpio:
            resultado.append("\n".join(limpio))
    return resultado


def quitar_formato(texto: str) -> str:
    """Quita los códigos, por si el formato está desactivado en .env."""
    return _CODIGOS.sub("", texto)
