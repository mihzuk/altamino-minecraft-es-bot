"""Textos que envía el bot. Edítalos aquí sin tocar la lógica.

Los mensajes largos usan las piezas de bot/estilo.py para que todos se vean igual.
"""

from bot.estilo import (
    CIERRE_MENU,
    LINEA_VACIA,
    SEPARADOR,
    VIÑETA,
    bloque,
    centrado,
    cierre,
    encabezado,
    fila_menu,
    limpiar_nick,
    lista,
    seccion,
    seccion_menu,
)

#el bot habla como Bigotes: un gato guardián, algo presumido, que espanta a los creepers
NOMBRE_BOT = "Bigotes"

#si cambias el prefijo, la ayuda y la bienvenida se actualizan solas
PREFIJO = "!"
P = PREFIJO

#la ayuda va por secciones, cada una con su comando: !ayuda-comunidad, !ayuda-juegos...
#clave -> (título, de qué va, filas (comando, descripción corta))
SECCIONES_AYUDA = {
    "comunidad": ("Comunidad", "reglas, perfiles, cumpleaños y rankings", [
        (f"{P}reglas", "las reglas de la comunidad"),
        (f"{P}perfil", "tu ficha o la de otro"),
        (f"{P}cumple", "15/03: te felicito ese día"),
        (f"{P}cumples", "los de esta semana"),
        (f"{P}gracias", "@alguien: dale las gracias"),
        (f"{P}top-gracias", "los más agradecidos"),
        (f"{P}top-rep", "los de más reputación"),
        (f"{P}top-actividad", "los más activos de la semana"),
        (f"{P}top-check", "los de más días de check-in"),
        (f"{P}top-quiz", "los mejores en los quizzes"),
    ]),
    "juegos": ("Juegos", "trivia, dado y más", [
        (f"{P}trivia", "una pregunta de Minecraft"),
        (f"{P}top-trivia", "los que más aciertan"),
        (f"{P}dado", "tiro un dado con la patita"),
        (f"{P}consejo", "un consejo de minero"),
        (f"{P}creeper", "...ssssss"),
    ]),
    "eventos": ("Eventos", "encuestas, sorteos y recordatorios", [
        (f"{P}encuesta", "pregunta / opción / opción"),
        (f"{P}votar", "vota en la encuesta del chat"),
        (f"{P}participar", "apúntate al sorteo del chat"),
        (f"{P}recordar", "30m regar el trigo"),
    ]),
}
#solo para líderes y curadores
SECCION_STAFF = ("Staff", "herramientas para moderar", [
    (f"{P}estado", "cómo estoy funcionando"),
    (f"{P}borrados", "mensajes borrados del chat"),
    (f"{P}sorteo", "30m premio: abre un sorteo"),
    (f"{P}sortear", "termina el sorteo ya"),
])

#más detalles de cada comando, para !ayuda <comando>
DETALLES_AYUDA = {
    "perfil": f"Con {P}perfil ves tu ficha. Con {P}perfil @alguien, la suya. "
              f"{P}perfil texto la da escrita.",
    "top": f"Rankings: {P}top-rep, {P}top-actividad (semana), {P}top-dia, {P}top-semana, "
           f"{P}top-check, {P}top-quiz, {P}top-trivia y {P}top-mensajes. {P}top solo es "
           "la reputación.",
    "top-actividad": "Los más activos de la semana en AltAmino. Para hoy: " + f"{P}top-dia.",
    "top-mensajes": "Los que más mensajes han escrito con Bigotes delante.",
    "top-quiz": "Sale cuando haya quizzes en la comunidad.",
    "trivia": "Responde con la letra (a, b, c, d) o con la respuesta. Solo vale tu primer "
              "intento y hay 30 segundos.",
    "encuesta": f"{P}encuesta ¿Mejor bioma? / Jungla / Desierto. De 2 a 6 opciones.",
    "votar": f"{P}votar 2 o {P}votar desierto. {P}resultados para ver cómo va y {P}cerrar "
             "para acabarla (quien la creó o el staff).",
    "participar": f"Te apunta al sorteo abierto. {P}sorteo te dice el premio y cuánto falta.",
    "recordar": f"{P}recordar 30m regar el trigo. {P}recordatorios para ver los tuyos y "
                f"{P}olvidar 1 para quitar uno. El tiempo puede ser 30m, 2h, 1d o 1h30m.",
    "sorteo": f"{P}sorteo 30m Un rango. Para varios ganadores: {P}sorteo 2h 3 Tres rangos.",
    "cumple": f"{P}cumple 15/03 guarda tu cumpleaños (solo el día y el mes) y ese día te "
              f"felicito en este chat. {P}cumple te dice cuál tengo apuntado y {P}cumple borrar "
              "lo quita.",
    "cumples": "Los cumpleaños de hoy y de los próximos 7 días.",
    "gracias": f"{P}gracias @alguien le da un punto de agradecimiento (también vale {P}rep). "
               "Hasta 3 al día, a personas distintas. Salen en su perfil y en "
               f"{P}top-gracias.",
    "borrados": f"{P}borrados muestra 5; {P}borrados 10, hasta 15. Solo la última hora.",
}

_PIE_AYUDA = bloque(LINEA_VACIA, centrado(f"Más detalles: {P}ayuda y el comando"), CIERRE_MENU)


def _indice(staff: bool) -> str:
    """!ayuda: el índice, con el comando de cada sección."""
    filas = [(f"{P}ayuda-{clave}", de_que) for clave, (_, de_que, _) in SECCIONES_AYUDA.items()]
    if staff:
        filas.append((f"{P}ayuda-staff", SECCION_STAFF[1]))
    return bloque(
        encabezado(NOMBRE_BOT, "el gato guardián de la comunidad"),
        LINEA_VACIA,
        seccion_menu("Menú", filas),
        _PIE_AYUDA,
    )


AYUDA = _indice(staff=False)
AYUDA_CON_STAFF = _indice(staff=True)


def ayuda_seccion(titulo: str, filas: list[tuple[str, str]]) -> str:
    """!ayuda-juegos y compañía: solo los comandos de esa sección."""
    return bloque(seccion_menu(titulo, filas), _PIE_AYUDA)


AYUDA_SECCIONES = {clave: ayuda_seccion(titulo, filas)
                   for clave, (titulo, _, filas) in SECCIONES_AYUDA.items()}
AYUDA_STAFF = ayuda_seccion(SECCION_STAFF[0], SECCION_STAFF[2])


def ayuda_comando(fila: tuple[str, str], detalle: str | None) -> str:
    """La ayuda de un solo comando: !ayuda trivia."""
    return bloque(
        fila_menu(*fila) if fila[1] else centrado("𓏲 " + fila[0]),
        *([LINEA_VACIA, centrado(detalle)] if detalle else []),
    )

SOLO_STAFF = "Ese comando es solo para el staff. Buen intento, pero a este gato no se le engaña."

#las filas de la ficha cambian según lo que se sepa de la persona
PERFIL_ENCABEZADO = encabezado("Ficha de {nombre}", "según mis bigotes")
ETIQUETA_NIVEL = "Nivel"
ETIQUETA_REPUTACION = "Reputación"
ETIQUETA_MENSAJES = "Mensajes"
ETIQUETA_DESDE = "Le conozco desde"
ETIQUETA_TRIVIA = "Aciertos en la trivia"
ETIQUETA_GRACIAS = "Gracias recibidas"

#tarjeta de perfil: la línea bajo el nombre y el texto corto que acompaña a la imagen
TARJETA_DESDE = "Le conozco desde el {desde}"
TARJETA_SIN_MENSAJES = "Aún no le he visto escribir por aquí"
PIE_PERFIL = "[C]✦ ꜰɪᴄʜᴀ ᴅᴇ {nombre} ✦\n[CI]según mis bigotes"


def perfil(nombre: str, filas: list[tuple[str, str]]) -> str:
    return bloque(
        PERFIL_ENCABEZADO.format(nombre=nombre),
        "",
        lista(filas, etiquetas_versalitas=True),
    )


#cuando Bigotes ve que alguien ha subido de nivel en AltAmino
SUBIDA_NIVEL = bloque(
    "[CB]✦ ¡{nombre} ha subido al nivel {nivel}! ✦",
    centrado("¡Enhorabuena! Sigue así y llegarás lejos"),
    cierre(),
)

#easter egg: cuando piden el perfil del propio bot
PERFIL_YO = bloque(
    encabezado("¡Oye, pero ese soy yo!", "bueno, ahí va mi ficha"),
    "",
    lista([
        ("Vidas", "9 (de momento)"),
        ("Creepers que han pasado", "0"),
        ("Siestas al día", "todas las que puedo"),
    ], etiquetas_versalitas=True),
    "",
    cierre(),
)

PERFIL_DESCONOCIDO = "Mmm, a esa persona todavía no la he olido por aquí. Que escriba algo y la apunto."

ESTADO = bloque(
    encabezado("Informe del gato guardián"),
    "",
    lista([
        ("Despierto desde hace", "{tiempo}"),
        ("Comandos respondidos", "{comandos}"),
        ("Miembros que conozco", "{usuarios}"),
    ], etiquetas_versalitas=True),
)

REGLAS = bloque(
    encabezado("Reglas de la casa", "las vigilo desde el tejado"),
    "",
    "1. Respeta a todos los miembros.",
    "2. Nada de spam ni publicidad.",
    "3. Publica contenido relacionado con Minecraft.",
    "4. Si tienes dudas, pregunta a un líder o curador.",
    "5. Los mensajes borrados quedan a la vista del staff durante una hora, para moderar.",
    "",
    SEPARADOR,
)

#el consejo elegido se pone debajo de este título
TITULO_CONSEJO = seccion("Consejo de Bigotes")

CONSEJOS = [
    "Nunca caves hacia abajo en línea recta, podrías caer en lava. Los gatos caemos de pie, tú no.",
    "Lleva siempre un cubo de agua: te salva de caídas y de la lava.",
    "Duerme en una cama para saltarte la noche y fijar tu punto de reaparición. Yo duermo en la tuya.",
    "¿Buscas diamantes? Baja cerca de la capa Y=-59, ahí es donde más salen.",
    "Pon antorchas en las cuevas para que no aparezcan monstruos.",
    "Ten un gato en casa: los creepers huyen de nosotros. De nada.",
]

DADO = "Empujo el dado con la patita y... ¡te salió un {numero}!"

CREEPER = "¿Un creeper? ¡Fffff! Conmigo cerca no se atreve a acercarse. ¡Miau!"

#{nombre} se cambia por el nick de quien entra
BIENVENIDA = bloque(
    encabezado("¡Bienvenido/a, {nombre}!", "soy " + NOMBRE_BOT + ", el gato guardián de la comunidad"),
    "",
    centrado("Escribe " + P + "ayuda para ver lo que sé hacer"),
    "",
    cierre(),
)

NOMBRE_POR_DEFECTO = "aventurero"

#bienvenida en el muro de quien entra en la comunidad ({nombre} se rellena con su nick)
BIENVENIDA_MURO = bloque(
    encabezado("¡Bienvenido/a, {nombre}!", "a la comunidad"),
    centrado("Soy " + NOMBRE_BOT + ", el gato guardián de por aquí"),
    centrado("Lee las reglas y pásate por el chat general"),
    centrado("Allí escribe " + P + "ayuda para conocerme"),
    cierre(),
)


def nombre(nick: str | None) -> str:
    """El nick listo para ponerlo en un mensaje: en una línea, no muy largo, y con nombre si no tiene."""
    return limpiar_nick(nick) or NOMBRE_POR_DEFECTO


#trivia de Minecraft
TRIVIA_EN_MARCHA = "Ya hay una pregunta en marcha en este chat. ¡Responde esa primero!"


def trivia_pregunta(pregunta: str, opciones: list[tuple[str, str]], segundos: int) -> str:
    return bloque(
        encabezado("Trivia de Minecraft", "responde con la letra o con la respuesta"),
        "",
        "[B]" + pregunta,
        *(f"{VIÑETA} {letra}) {texto}" for letra, texto in opciones),
        "",
        centrado(f"Hay {segundos} segundos para responder. Solo vale el primer intento de cada uno"),
    )


#{nombre}, {letra}, {respuesta} y {total} se rellenan al acertar
TRIVIA_ACIERTO = bloque(
    "[CB]✦ ¡{nombre} ha acertado! ✦",
    centrado("Era la {letra}) {respuesta}"),
    centrado("Lleva {total} aciertos en la trivia"),
    cierre(),
)

#cuando alguien falla; solo cuenta su primer intento, así que no puede volver a probar
TRIVIA_FALLO = "Esa no es, {nombre}. Solo valía tu primer intento, ¡suerte en la próxima!"

TRIVIA_TIEMPO = bloque(
    "[CB]✦ ¡Se acabó el tiempo! ✦",
    centrado("La respuesta era la {letra}) {respuesta}"),
    cierre("a la próxima será"),
)

#mensajes borrados (solo para el staff)
BORRADOS_VACIO = "No he visto borrar ningún mensaje en este chat en la última hora."
#se añade al autor cuando el mensaje lo quitó el staff o AltAmino, no su autor
MARCA_MODERACION = " (quitado por moderación)"


def borrados(cantidad: int, filas: list[tuple[str, str]]) -> str:
    return bloque(
        encabezado("Mensajes borrados", f"los últimos {cantidad} de este chat"),
        "",
        lista(filas),
    )


#ranking de la comunidad
TOP_SUBTITULOS = {
    "reputacion": "reputación total en AltAmino",
    "dia": "los más activos de hoy en AltAmino",
    "semana": "los más activos de la semana en AltAmino",
    "check": "días seguidos de check-in en AltAmino",
    "quiz": "los mejores en los quizzes de AltAmino",
    "trivia": "aciertos en la trivia de Minecraft",
    "mensajes": "mensajes que les he visto escribir",
    "gracias": f"gracias recibidas con {P}gracias",
}
#{valor} y {nivel} se rellenan con los datos de cada puesto
TOP_FILA_NATIVA = "{valor} de reputación · nivel {nivel}"
TOP_FILA_ACTIVIDAD = "nivel {nivel}"
TOP_FILA_CHECKIN = "{dias} días seguidos · nivel {nivel}"

#tarjeta del ranking
TITULO_TOP = "Top de la comunidad"
PIE_TOP = "[C]✦ ᴛᴏᴘ ᴅᴇ ʟᴀ ᴄᴏᴍᴜɴɪᴅᴀᴅ ✦\n[CI]{subtitulo}"
TOP_FILA_TRIVIA = "{valor} aciertos"
TOP_FILA_MENSAJES = "{valor} mensajes"
TOP_FILA_GRACIAS = "{valor} gracias"

TOP_AYUDA = bloque(
    seccion("Rankings disponibles"),
    lista([
        (f"{P}top-rep", "reputación total en AltAmino"),
        (f"{P}top-actividad", "los más activos de la semana"),
        (f"{P}top-dia", "los más activos de hoy"),
        (f"{P}top-check", "días seguidos de check-in"),
        (f"{P}top-quiz", "los mejores en los quizzes"),
        (f"{P}top-trivia", "aciertos en la trivia de Bigotes"),
        (f"{P}top-mensajes", "mensajes que he visto"),
        (f"{P}top-gracias", "gracias recibidas de otros miembros"),
    ]),
)
TOP_VACIO = "Todavía no hay nadie en este ranking. ¡Sé el primero!"
TOP_ERROR = (
    "No he podido consultar el ranking de AltAmino ahora mismo. "
    f"Prueba con {P}top-trivia o {P}top-mensajes."
)


def top(subtitulo: str, filas: list[tuple[str, str]]) -> str:
    lineas = []
    for puesto, (nombre, valor) in enumerate(filas, start=1):
        linea = f"{VIÑETA} {puesto}. {nombre} — {valor}"
        #los tres primeros en negrita
        lineas.append("[B]" + linea if puesto <= 3 else linea)
    return bloque(
        encabezado("Top de la comunidad", subtitulo),
        "",
        *lineas,
        "",
        cierre(),
    )


#encuestas
ENCUESTA_FORMATO = bloque(
    seccion("Cómo hacer una encuesta"),
    f"Escribe {P}encuesta, la pregunta y de 2 a 6 opciones, separadas con /",
    f"Por ejemplo: {P}encuesta ¿Mejor bioma? / Jungla / Desierto / Taiga",
)
ENCUESTA_EN_MARCHA = f"Ya hay una encuesta en este chat. Mira cómo va con {P}resultados."
ENCUESTA_NINGUNA = f"No hay ninguna encuesta abierta en este chat. Crea una con {P}encuesta."
VOTO_APUNTADO = "Voto apuntado: {opcion}. Si cambias de idea, vota otra vez."
VOTO_NO_VALIDO = f"Esa opción no existe. Vota con el número (del 1 al {{maximo}}), por ejemplo {P}votar 1."
CERRAR_SIN_PERMISO = "Solo quien creó la encuesta o el staff pueden cerrarla."

#largo de las barras de resultados
_LARGO_BARRA = 8


def encuesta(autor: str, pregunta: str, opciones: list[str], minutos: int) -> str:
    return bloque(
        encabezado("Encuesta", f"de {autor}"),
        "",
        "[B]" + pregunta,
        *(f"{VIÑETA} {i}. {opcion}" for i, opcion in enumerate(opciones, start=1)),
        "",
        centrado(f"Vota con {P}votar y el número. Se cierra en {minutos} minutos"),
    )


def _barra(votos: int, total: int) -> str:
    llenos = round(_LARGO_BARRA * votos / total) if total else 0
    return "▰" * llenos + "▱" * (_LARGO_BARRA - llenos)


def resultados(pregunta: str, opciones: list[str], recuento: list[int], final: bool) -> str:
    total = sum(recuento)
    maximo = max(recuento) if total else None
    lineas = []
    for opcion, votos in zip(opciones, recuento, strict=True):
        porcentaje = round(100 * votos / total) if total else 0
        #la barra va primero para que todas queden alineadas, sea cual sea el largo de la opción
        linea = f"{_barra(votos, total)} {opcion} · {votos} ({porcentaje} %)"
        #al cerrar, la ganadora (o las empatadas) en negrita
        lineas.append("[B]" + linea if final and votos == maximo else linea)
    pie = f"{total} voto" + ("" if total == 1 else "s")
    return bloque(
        encabezado("Resultado final" if final else "Resultados", "encuesta cerrada" if final else "de momento"),
        "",
        "[B]" + pregunta,
        *lineas,
        "",
        centrado(pie),
        *([cierre()] if final else []),
    )


#sorteos
SORTEO_FORMATO = bloque(
    seccion("Cómo abrir un sorteo"),
    f"Escribe {P}sorteo, cuánto dura y el premio",
    f"Por ejemplo: {P}sorteo 30m Un rango especial",
    f"Para varios ganadores, pon cuántos antes del premio: {P}sorteo 2h 3 Tres rangos",
    "El tiempo puede ser 30m, 2h, 1d o 1h30m (como mucho 7 días)",
)
SORTEO_NINGUNO = "No hay ningún sorteo abierto en este chat."
SORTEO_EN_MARCHA = f"Ya hay un sorteo abierto en este chat. Míralo con {P}sorteo."
PARTICIPAR_OK = "¡Apuntado! Ya van {total} en el sorteo. Suerte, que mis bigotes no hacen trampas."
PARTICIPAR_YA = "Ya estabas apuntado. Van {total} en el sorteo."


def _ganadores(cantidad: int) -> str:
    return "1 ganador" if cantidad == 1 else f"{cantidad} ganadores"


def sorteo_anuncio(premio: str, ganadores: int, dura: str) -> str:
    return bloque(
        encabezado("¡Sorteo!", f"{_ganadores(ganadores)} · termina en {dura}"),
        "",
        "[CB]" + premio,
        "",
        centrado(f"Escribe {P}participar para apuntarte"),
        cierre(),
    )


def sorteo_estado(premio: str, participantes: int, ganadores: int, quedan: str) -> str:
    return bloque(
        seccion("Sorteo en marcha"),
        lista([
            ("Premio", premio),
            ("Participantes", str(participantes)),
            ("Ganadores", str(ganadores)),
            ("Termina en", quedan),
        ], etiquetas_versalitas=True),
        "",
        f"Apúntate con {P}participar",
    )


def sorteo_resultado(premio: str, ganadores: list[str], participantes: int) -> str:
    if not ganadores:
        return bloque(
            encabezado("Sorteo terminado", premio),
            "",
            centrado("Nadie se apuntó, así que el premio se queda en mi cama. ¡Miau!"),
        )
    titulo = "¡Tenemos ganador!" if len(ganadores) == 1 else "¡Tenemos ganadores!"
    return bloque(
        encabezado(titulo, premio),
        "",
        *(f"[CB]@{nombre}" for nombre in ganadores),
        "",
        centrado(f"Entre {participantes} participantes. ¡Enhorabuena!"),
        cierre(),
    )


#recordatorios
RECORDAR_FORMATO = bloque(
    seccion("Cómo pedir un recordatorio"),
    f"Escribe {P}recordar, cuándo y qué",
    f"Por ejemplo: {P}recordar 30m regar el trigo",
    "El tiempo puede ser 30m, 2h, 1d o 1h30m (de 1 minuto a 7 días)",
)
RECORDAR_OK = "Hecho, te lo recuerdo en {cuando}. Palabra de gato."
RECORDAR_LIMITE = f"Ya tienes {{maximo}} recordatorios pendientes. Quita alguno con {P}olvidar."
RECORDATORIOS_VACIO = f"No tienes recordatorios pendientes. Pide uno con {P}recordar."
OLVIDAR_NO = f"No encuentro ese recordatorio. Mira el número con {P}recordatorios y usa {P}olvidar 1."
OLVIDAR_OK = "Listo, ya no te recordaré: {texto}"


def recordatorios(filas: list[tuple[str, str]]) -> str:
    return bloque(
        seccion("Tus recordatorios"),
        *(f"{VIÑETA} {i}. {texto} — {cuando}" for i, (texto, cuando) in enumerate(filas, start=1)),
        "",
        f"Para quitar uno: {P}olvidar y su número",
    )


def recordatorio(nombre: str, texto: str) -> str:
    return bloque(
        "[CB]✦ ʀᴇᴄᴏʀᴅᴀᴛᴏʀɪᴏ ✦",
        centrado(f"@{nombre}, me pediste que te recordara:"),
        "[CB]" + texto,
        cierre(),
    )


#cumpleaños
CUMPLE_FORMATO = bloque(
    seccion("Cómo guardar tu cumpleaños"),
    f"Escribe {P}cumple y el día y el mes",
    f"Por ejemplo: {P}cumple 15/03",
    "Solo guardo el día y el mes, nunca el año",
)
CUMPLE_OK = "¡Apuntado! El {fecha} te felicitaré en este chat. Los gatos nunca olvidan."
CUMPLE_TUYO = f"Tengo apuntado tu cumpleaños el {{fecha}}. Para quitarlo: {P}cumple borrar."
CUMPLE_BORRADO = "Hecho, ya no tengo apuntado tu cumpleaños."
CUMPLE_NO_HAY = f"No tengo apuntado tu cumpleaños. Guárdalo con {P}cumple 15/03."
CUMPLES_VACIO = f"Nadie cumple años esta semana. Guarda el tuyo con {P}cumple 15/03."


def cumples(filas: list[tuple[str, str]]) -> str:
    """!cumples: (nombre, cuándo)."""
    return bloque(
        seccion("Cumpleaños de la semana"),
        lista(filas),
        "",
        f"Guarda el tuyo con {P}cumple 15/03",
    )


def felicitacion(nombre: str) -> str:
    return bloque(
        encabezado("¡Feliz cumpleaños!", "de parte de toda la comunidad"),
        "",
        f"[CB]@{nombre}",
        "",
        centrado("Que tengas un día lleno de diamantes y sin creepers"),
        centrado("Te traigo un pescado de regalo, no preguntes de dónde"),
        cierre(),
    )


#agradecimientos (!gracias)
GRACIAS_FORMATO = f"¿A quién le das las gracias? Menciónalo: {P}gracias @alguien"
GRACIAS_A_TI_MISMO = "Darte las gracias a ti mismo... muy de gato, pero no cuenta."
GRACIAS_AL_BOT = "¡Miau! Me lo apunto en el corazón, pero los puntos son para los demás."
GRACIAS_REPETIDAS = "Ya le has dado las gracias hoy. Vuelve mañana."
GRACIAS_LIMITE = "Hoy ya has dado las gracias {maximo} veces. Mañana podrás dar más."
GRACIAS_OK = bloque(
    "[CB]✦ ¡{de} le da las gracias a {para}! ✦",
    centrado("Ya tiene {total} {puntos} de agradecimiento"),
)
