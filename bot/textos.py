"""Textos que envía el bot. Edítalos aquí sin tocar la lógica.

Los mensajes largos usan las piezas de bot/estilo.py para que todos se vean igual.
"""

from bot import datos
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
    mencion,
    seccion,
    seccion_menu,
    versalitas,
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
        (f"{P}staff", "quién es el staff"),
        (f"{P}perfil", "tu ficha o la de otro"),
        (f"{P}cumple", "15/03: te felicito ese día"),
        (f"{P}cumples", "los de esta semana"),
        (f"{P}gracias", "@alguien: dale las gracias"),
        (f"{P}unete", "enlace: llévame a otro chat"),
        (f"{P}top-gracias", "los más agradecidos"),
        (f"{P}top-rep", "los de más reputación"),
        (f"{P}top-actividad", "los más activos de la semana"),
        (f"{P}top-check", "los de más días de check-in"),
        (f"{P}top-quiz", "los mejores en los quizzes"),
    ]),
    "juegos": ("Juegos", "trivia, ship, ruleta y más", [
        (f"{P}trivia", "una pregunta de Minecraft"),
        (f"{P}top-trivia", "los que más aciertan"),
        (f"{P}ship", "@a @b: ¿hacen buena pareja?"),
        (f"{P}8ball", "pregúntale a mi bola mágica"),
        (f"{P}ruleta", "a ver qué te toca"),
        (f"{P}server", "dirección: ¿está encendido?"),
        (f"{P}dado", "tiro un dado con la patita"),
        (f"{P}consejo", "un consejo de minero"),
        (f"{P}creeper", "...ssssss"),
    ]),
    "roleplay": ("Roleplay", "abrazos, regalos y más", [
        (f"{P}abrazar", "@alguien: un abrazo"),
        (f"{P}acariciar", "@alguien: como a un lobo"),
        (f"{P}chocar", "@alguien: chocad esos cinco"),
        (f"{P}saludar", "@alguien: hola desde una torre"),
        (f"{P}regalar", "@alguien: un diamante o algo mejor"),
        (f"{P}pastel", "@alguien: compartid un pastel"),
        (f"{P}proteger", "@alguien: fuera, creepers"),
        (f"{P}domesticar", "@alguien: un hueso y listo"),
        (f"{P}golpear", "@alguien: con espada de madera"),
        (f"{P}empujar", "@alguien: al lago, no a la lava"),
        (f"{P}flecha", "@alguien: de juguete, tranquilo"),
        (f"{P}bola", "@alguien: bola de nieve"),
        (f"{P}bailar", "también llorar, dormir, comer..."),
        (f"{P}casarse", "@alguien: pide matrimonio"),
        (f"{P}bloquear", "@alguien: que no te haga roleplay"),
    ]),
    "economia": ("Economía", "esmeraldas, minar y vender", [
        (f"{P}diario", "esmeraldas gratis cada día"),
        (f"{P}minar", "piedra, hierro, diamantes..."),
        (f"{P}pescar", "peces y alguna sorpresa"),
        (f"{P}talar", "troncos y manzanas"),
        (f"{P}inventario", "lo que llevas encima"),
        (f"{P}vender", "diamante 2, o todo"),
        (f"{P}recetas", "lo que se puede craftear"),
        (f"{P}craftear", "pico de hierro, palos..."),
        (f"{P}misiones", "tus misiones de hoy"),
        (f"{P}esmeraldas", "tu saldo o el de @alguien"),
        (f"{P}top-esmeraldas", "los más ricos"),
    ]),
    "tienda": ("Tienda y mercado", "títulos, mascotas y comercio", [
        (f"{P}tienda", "títulos y mascotas a la venta"),
        (f"{P}comprar", "lobo, leyenda..."),
        (f"{P}titulo", "el título que se ve en tu perfil"),
        (f"{P}mascota", "tu mascota hace algo"),
        (f"{P}dar", "@alguien 50, o 3 diamante"),
        (f"{P}mercado", "compra y vende a otros"),
    ]),
    "eventos": ("Eventos", "encuestas, sorteos y recordatorios", [
        (f"{P}encuesta", "pregunta / opción / opción"),
        (f"{P}votar", "vota en la encuesta del chat"),
        (f"{P}participar", "apúntate al sorteo del chat"),
        (f"{P}recordar", "30m regar el trigo"),
        (f"{P}eventos", "lo que viene en la comunidad"),
        (f"{P}voy", "apúntate al próximo evento"),
    ]),
}
#solo para líderes y curadores
SECCION_STAFF = ("Staff", "herramientas para moderar", [
    (f"{P}estado", "cómo estoy funcionando"),
    (f"{P}borrados", "mensajes borrados del chat"),
    (f"{P}sorteo", "30m premio: abre un sorteo"),
    (f"{P}sortear", "termina el sorteo ya"),
    (f"{P}salir", "me voy de este chat"),
    (f"{P}novedades", "aquí: aviso de versiones nuevas"),
    (f"{P}mantenimiento", "motivo: aviso y me apago"),
    (f"{P}config", "mis ajustes"),
    (f"{P}regla", "añadir o quitar normas"),
    (f"{P}evento", "5/12 18:00 título: crea un evento"),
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
    "eventos": f"Los próximos eventos con su número. Apúntate con {P}voy y el número, o {P}voy solo "
               f"para el próximo de este chat. {P}novoy para borrarte. Te aviso un día antes, una hora "
               "antes y al empezar.",
    "voy": f"{P}voy 3 te apunta al evento 3; {P}voy solo, al próximo de este chat. {P}novoy para borrarte.",
    "evento": f"{P}evento 5/12 18:00 Torneo de construcción crea un evento en este chat (con la hora de "
              f"la comunidad). {P}evento borrar 3 lo cancela y avisa a los apuntados.",
    "regla": f"{P}regla añadir texto pone una norma nueva, {P}regla quitar 2 quita la segunda y "
             f"{P}regla restaurar vuelve a las de siempre. Salen en {P}reglas y en la bienvenida. El "
             f"enlace al blog de normas se pone con {P}config normas.",
    "config": f"{P}config enseña los ajustes. {P}config tarjetas no cambia uno y {P}config tarjetas "
              "quitar lo deja como estaba.",
    "mantenimiento": f"{P}mantenimiento actualizando funciones: aviso en mis chats, pongo el aviso "
                     "en mi biografía y me apago. Al encenderme otra vez, aviso de que he vuelto.",
    "diario": "Una vez al día. Si vienes días seguidos, la racha te da más esmeraldas.",
    "minar": f"Consigues materiales y luego hay que esperar 10 minutos. Igual con {P}pescar y "
             f"{P}talar. Véndelos con {P}vender.",
    "inventario": f"Tus esmeraldas y materiales, y lo que vale cada cosa. También {P}bolsa. "
                  f"Con @alguien, el suyo.",
    "recetas": f"Lo que se craftea y con qué. Las herramientas mejoran {P}minar, {P}pescar o "
               f"{P}talar para siempre: dan más y mejores cosas.",
    "craftear": f"{P}craftear palos (con 1 tronco), {P}craftear pico de hierro... Mira "
                f"{P}recetas para ver qué necesitas.",
    "misiones": "Tres misiones cada día, distintas para cada uno. Al completarlas ganas "
                "esmeraldas sin hacer nada más.",
    "comprar": f"{P}comprar lobo o {P}comprar leyenda. Lo que compras se pone solo; con {P}titulo "
               f"y {P}mascota cambias entre los que tengas.",
    "titulo": f"{P}titulo enseña los tuyos. {P}titulo leyenda se pone ese y {P}titulo quitar lo quita.",
    "mascota": f"{P}mascota hace que tu mascota haga algo. {P}mascota lobo cambia a otra de las tuyas.",
    "dar": f"{P}dar @alguien 50 le da 50 esmeraldas. {P}dar @alguien 3 diamante le da materiales.",
    "mercado": f"{P}mercado enseña las ofertas. {P}mercado vender diamante 3 100 pone 3 diamantes "
               f"a la venta por 100 esmeraldas. {P}mercado comprar 2 compra la oferta #2 y "
               f"{P}mercado quitar 2 retira la tuya. Hasta 3 ofertas por persona.",
    "vender": f"{P}vender diamante 2, {P}vender carbón (todo el carbón) o {P}vender todo. "
              f"Mira lo que vale cada cosa en {P}inventario.",
    "server": f"{P}server mc.ejemplo.com dice si un servidor de Minecraft Java está encendido, "
              "cuántos juegan y su versión.",
    "novedades": f"{P}novedades aquí: aviso en este chat cuando sale una versión o snapshot de "
                 f"Minecraft. {P}novedades no lo quita.",
    "unete": f"{P}unete y el enlace de un chat público de la comunidad: entro y saludo. "
             f"Para que me vaya de un chat, el staff o su anfitrión escribe allí {P}salir.",
    "ship": f"{P}ship @a @b mira cuánto pegan dos personas. Con una sola mención, tú y esa "
            "persona. El resultado de cada pareja es siempre el mismo, así que no vale repetir.",
    "8ball": f"{P}8ball ¿Encontraré diamantes hoy? y la bola mágica de Bigotes te responde.",
    "bailar": f"Acciones sin mención: {P}bailar, {P}llorar, {P}dormir, {P}comer, {P}saltar y "
              f"{P}construir.",
    "casarse": f"{P}casarse @alguien. Tiene 5 minutos para {P}aceptar o {P}rechazar. "
               f"Sale en el perfil de los dos. {P}divorcio para separaros.",
    "bloquear": f"{P}bloquear @alguien hace que no pueda usar el roleplay contigo. "
                f"{P}desbloquear @alguien lo quita.",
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
ETIQUETA_PAREJA = "Casado/a con"
ETIQUETA_ESMERALDAS = "Esmeraldas"
ETIQUETA_TITULO = "Título"
ETIQUETA_MASCOTA = "Mascota"

#tarjeta de perfil: la línea bajo el nombre y el texto corto que acompaña a la imagen
TARJETA_DESDE = "Le conozco desde el {desde}"
TARJETA_SIN_MENSAJES = "Aún no le he visto escribir por aquí"
TARJETA_CASADO = "Casado/a con {pareja}"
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

#las normas están en bot/datos/reglas.json y el staff las cambia con !regla
def reglas(normas: list[str], enlace: str = "") -> str:
    return bloque(
        encabezado("Reglas de la casa", "las vigilo desde el tejado"),
        "",
        *(f"{i}. {norma}" for i, norma in enumerate(normas, start=1)),
        *(["", f"[I]Todas las normas: {enlace}"] if enlace else []),
        "",
        SEPARADOR,
    )


#cuántas normas salen en la bienvenida (las primeras)
NORMAS_EN_BIENVENIDA = 3


def _resumen_normas(normas: list[str], enlace: str) -> list[str]:
    lineas = [f"{i}. {norma}" for i, norma in enumerate(normas[:NORMAS_EN_BIENVENIDA], start=1)]
    lineas.append(f"[I]Todas las normas: {enlace}" if enlace else f"[I]Todas las normas: {P}reglas")
    return lineas


def _lineas_staff(lideres: list[str], curadores: list[str]) -> list[str]:
    lineas = []
    if lideres:
        lineas.append(f"{VIÑETA} Líderes: " + ", ".join(nombre(n) for n in lideres))
    if curadores:
        lineas.append(f"{VIÑETA} Curadores: " + ", ".join(nombre(n) for n in curadores))
    return lineas


def staff_actual(lideres: list[str], curadores: list[str]) -> str:
    if not lideres and not curadores:
        return STAFF_DESCONOCIDO
    return bloque(
        seccion("El staff de la comunidad"),
        *_lineas_staff(lideres, curadores),
        "",
        "Si tienes un problema o una duda, escríbeles",
    )


STAFF_DESCONOCIDO = "Ahora mismo no puedo ver quién es el staff. Prueba en un rato."
REGLA_FORMATO = (f"Así: {P}regla añadir texto, {P}regla quitar 2 o {P}regla restaurar "
                 "(vuelve a las de siempre)")
REGLA_ANADIDA = "Hecho, norma añadida. Ya hay {total}."
REGLA_NO_ANADIDA = "No he podido añadirla: como mucho 15 normas de 200 letras cada una."
REGLA_QUITADA = "Hecho, quitada la norma: {texto}"
REGLA_NO_EXISTE = f"No hay norma con ese número. Mira la lista con {P}reglas"
REGLAS_RESTAURADAS = "Hecho, vuelven a estar las normas de siempre."

#el consejo elegido se pone debajo de este título
TITULO_CONSEJO = seccion("Consejo de Bigotes")

#los consejos están en bot/datos/consejos.json
CONSEJOS = datos.cargar("consejos")["consejos"]

DADO = "Empujo el dado con la patita y... ¡te salió un {numero}!"

CREEPER = "¿Un creeper? ¡Fffff! Conmigo cerca no se atreve a acercarse. ¡Miau!"

#{nombre} se cambia por el nick de quien entra
def bienvenida(nombre_nuevo: str, normas: list[str], enlace: str, lideres: list[str],
               curadores: list[str]) -> str:
    """Bienvenida en el chat a quien entra: las normas más importantes, el staff y por dónde empezar."""
    staff = _lineas_staff(lideres, curadores)
    return bloque(
        encabezado("¡Bienvenido/a, {nombre}!", "soy " + NOMBRE_BOT + ", el gato guardián de la comunidad")
        .replace("{nombre}", nombre_nuevo),
        "",
        seccion("Lo más importante"),
        *_resumen_normas(normas, enlace),
        *(["", seccion("El staff"), *staff] if staff else []),
        "",
        centrado(f"Para empezar: {P}ayuda, {P}perfil y {P}diario"),
        cierre(),
    )

NOMBRE_POR_DEFECTO = "aventurero"

def bienvenida_muro(nombre_nuevo: str, normas: list[str], enlace: str, lideres: list[str],
                    curadores: list[str]) -> str:
    """Bienvenida en el muro de quien entra en la comunidad."""
    staff = _lineas_staff(lideres, curadores)
    return bloque(
        encabezado("¡Bienvenido/a, {nombre}!", "a la comunidad").replace("{nombre}", nombre_nuevo),
        centrado("Soy " + NOMBRE_BOT + ", el gato guardián de por aquí"),
        "",
        seccion("Lo más importante"),
        *_resumen_normas(normas, enlace),
        *(["", seccion("El staff"), *staff] if staff else []),
        "",
        centrado("Pásate por el chat general y escribe " + P + "ayuda para conocerme"),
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
    "esmeraldas": "los que más esmeraldas tienen",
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
TOP_FILA_ESMERALDAS = "{valor} esmeraldas"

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
        (f"{P}top-esmeraldas", "los más ricos de la comunidad"),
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
        *(f"[CB]{mencion(nombre)}" for nombre in ganadores),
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
        centrado(f"{mencion(nombre)}, me pediste que te recordara:"),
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
        f"[CB]{mencion(nombre)}",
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
    return centrado(f"✦ {frase} ✦")


#juegos rápidos
BOLA_FORMATO = f"Hazme una pregunta: {P}8ball ¿Encontraré diamantes hoy?"


def bola_magica(pregunta: str, respuesta: str) -> str:
    return bloque(
        "[CB]✦ ʟᴀ ʙᴏʟᴀ ᴍᴀɢɪᴄᴀ ✦",
        "[CI]" + pregunta,
        "",
        centrado(respuesta),
    )


def ruleta(nombre: str, premio: str) -> str:
    return bloque(
        "[CB]✦ ʀᴜʟᴇᴛᴀ ᴅᴇ ʙɪɢᴏᴛᴇꜱ ✦",
        centrado(f"{nombre} gira la ruleta y le toca..."),
        "[CB]" + premio,
    )


SHIP_FORMATO = f"Menciona a dos personas ({P}ship @a @b) o a una para mirarla contigo."
SHIP_MISMO = "Quererse a uno mismo está muy bien, pero para el ship hacen falta dos."
SHIP_BIGOTES = "Con Bigotes cualquiera hace buena pareja. Es un hecho científico"
PIE_SHIP = "[C]✦ {a} + {b}: {porcentaje}% ✦"


def ship(a: str, b: str, porcentaje: int, barra: str, pareja: str, frase: str) -> str:
    return bloque(
        encabezado(f"{a} + {b}", pareja),
        "",
        f"[CB]{porcentaje}%",
        centrado(barra),
        centrado(frase),
    )


#matrimonio
CASARSE_FORMATO = f"¿Con quién te quieres casar? Menciónalo: {P}casarse @alguien"
CASARSE_MISMO = "Quererse a uno mismo está muy bien, pero para casarse hacen falta dos."
CASARSE_BIGOTES = "Me halagas, pero estoy casado con mi trabajo: vigilar la comunidad. ¡Miau!"
CASARSE_YA_CASADO = f"Ya estás casado/a. Si quieres separarte: {P}divorcio"
CASARSE_OTRO_CASADO = "{nombre} ya está casado/a con otra persona."
CASARSE_LLEGO_TARDE = "Demasiado tarde: uno de los dos ya se ha casado con otra persona."
SIN_PROPUESTA = "Nadie te ha pedido matrimonio (o ya pasaron los 5 minutos)."
RECHAZO = "{para} ha rechazado la propuesta de {de}. Bigotes le trae un pescado para consolarle."
DIVORCIO_NO = "No estás casado/a con nadie."
DIVORCIO_OK = "Hecho. Ya no estás casado/a con {pareja}. Bigotes se queda con el gato."


def propuesta(de: str, para: str) -> str:
    return bloque(
        "[CB]✦ ᴘʀᴏᴘᴜᴇꜱᴛᴀ ᴅᴇ ᴍᴀᴛʀɪᴍᴏɴɪᴏ ✦",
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


#llevar a Bigotes a otros chats
UNETE_FORMATO = (f"Pásame el enlace del chat: {P}unete y el enlace. "
                 "Lo sacas en el chat, con Compartir.")
UNETE_NO_ES_CHAT = "Ese enlace no es de un chat, o no lo entiendo. Cópialo con Compartir en el chat."
UNETE_OTRA_COMUNIDAD = "Ese chat es de otra comunidad. Solo voy a chats de esta."
UNETE_NO_PUBLICO = "Solo puedo entrar en chats públicos."
UNETE_YA_ESTOY = "¡Ya estoy en ese chat! Los gatos no pueden estar en dos sitios a la vez... ¿o sí?"
UNETE_LLENO = (f"Ya estoy en {{maximo}} chats, no doy para más. El staff puede sacarme de alguno "
               f"con {P}salir.")
UNETE_ERROR = "No he podido entrar en ese chat ahora mismo. Prueba en un rato."
UNETE_OK = "¡Hecho! Ya estoy en «{titulo}». Allá voy, con los bigotes bien peinados."
SALUDO_UNETE = bloque(
    "[CB]✦ ¡Hola a todos! ✦",
    centrado("Soy " + NOMBRE_BOT + ", el gato guardián de la comunidad"),
    centrado("Me ha traído {nombre}"),
    centrado(f"Escribe {P}ayuda para conocerme"),
)
SALIR_NO = "Solo el staff o el anfitrión del chat pueden pedirme que me vaya."
SALIR_ERROR = "No he podido salir del chat. Prueba otra vez en un rato."
DESPEDIDA_SALIR = "¡Me voy! Si me echáis de menos, ya sabéis dónde encontrarme. ᓚᘏᗢ"


#servicios de fuera
SERVER_FORMATO = f"Dime la dirección del servidor: {P}server mc.ejemplo.com"
SERVER_ERROR = "No he podido preguntar por ese servidor ahora mismo. Prueba en un rato."
SERVER_APAGADO = "El servidor {direccion} está apagado o no responde. Igual está durmiendo la siesta."


def servidor(direccion: str, filas: list[tuple[str, str]]) -> str:
    return bloque(
        seccion("Servidor de Minecraft"),
        f"[B]{direccion} ● encendido",
        lista(filas, etiquetas_versalitas=True),
    )


NOVEDADES_FORMATO = (f"Con {P}novedades aquí aviso en este chat cuando sale una versión nueva "
                     f"de Minecraft. {P}novedades no lo quita.")
NOVEDADES_OK = "Hecho: avisaré aquí cuando salga una versión o snapshot nueva de Minecraft."
NOVEDADES_QUITADAS = "Hecho: ya no aviso de las versiones nuevas."
NOVEDADES_AQUI = f"Ya aviso aquí de las versiones nuevas. Para quitarlo: {P}novedades no"


def version_nueva(tipo: str, version: str) -> str:
    if tipo == "estable":
        titulo, detalle = "¡Nueva versión de Minecraft!", "ya se puede jugar"
    else:
        titulo, detalle = "Nueva snapshot de Minecraft", "versión de prueba, para curiosos"
    return bloque(
        encabezado(titulo, detalle),
        "",
        f"[CB]{version}",
        cierre(),
    )


#economía
DIARIO_YA = "Ya has cobrado hoy. Vuelve mañana, que los aldeanos no regalan esmeraldas dos veces."


def diario(esmeraldas: int, racha: int, total: int) -> str:
    racha_texto = f"Racha de {racha} días seguidos" if racha > 1 else "Vuelve mañana para empezar una racha"
    return bloque(
        "[CB]✦ ʀᴇᴄᴏᴍᴘᴇɴꜱᴀ ᴅɪᴀʀɪᴀ ✦",
        centrado(f"+{esmeraldas} esmeraldas"),
        centrado(racha_texto),
        centrado(f"Ahora tienes {total}"),
    )


ESPERA_ACCION = f"Aún estás descansando. Podrás {P}{{accion}} otra vez en {{cuando}}."


def accion_economia(frase: str, espera: str, herramienta: str | None = None) -> str:
    con = f" · con {herramienta}" if herramienta else ""
    return bloque(
        centrado(f"✦ {frase} ✦"),
        f"[CI]Véndelo con {P}vender · otra vez en {espera}{con}",
    )


def inventario(nombre: str, esmeraldas: str, filas: list[tuple[str, str]],
               herramientas: list[str] | None = None) -> str:
    return bloque(
        seccion(f"Inventario de {nombre}"),
        f"[B]Esmeraldas: {esmeraldas}",
        *([f"[I]Herramientas: {', '.join(herramientas)}"] if herramientas else []),
        lista(filas) if filas else f"Vacío. Prueba con {P}minar, {P}pescar o {P}talar.",
    )


ESMERALDAS_TUYAS = "Tienes {cantidad} esmeraldas."
ESMERALDAS_DE = "{nombre} tiene {cantidad} esmeraldas."
VENDER_FORMATO = f"¿Qué vendes? {P}vender diamante 2, {P}vender carbón o {P}vender todo"
VENDER_NADA = f"No tienes nada que vender. Prueba con {P}minar, {P}pescar o {P}talar."
VENDER_NO_TIENES = "No tienes tantos. De {material} tienes {tienes}."
VENDER_OK = "Vendido: {cosas}. Ganas {ganado} esmeraldas y ahora tienes {total}."


#cuando alguien se va de un chat (solo si BOT_DESPEDIDA=si)
DESPEDIDA = "{nombre} se ha ido del chat. ¡Hasta pronto! Bigotes le guarda el sitio. ᓚᘏᗢ"
VENDER_SIN_PRECIO = "{material} no se puede vender: sirve para craftear."
MISION_COMPLETA = "[CB]✦ ¡Misión cumplida! {mision}: +{premio} esmeraldas ✦"


def recetas(filas: list[tuple[str, str]]) -> str:
    return bloque(
        seccion("Mesa de crafteo"),
        lista(filas),
        "",
        f"Craftea con {P}craftear y el nombre",
    )


CRAFTEAR_FORMATO = f"¿Qué quieres craftear? Por ejemplo: {P}craftear palos. Mira {P}recetas."
CRAFTEAR_FALTA = "Te falta material para {cosa}. Necesitas: {necesitas}."
CRAFTEAR_YA_LA_TIENES = "Ya tienes {herramienta}. Las herramientas de Bigotes no se rompen."
CRAFTEAR_OK = "Crafteado: {cosa} (gastas {gasto})."
CRAFTEAR_HERRAMIENTA = f"¡Has crafteado {{herramienta}}! Desde ahora te irá mejor al usar {P}{{accion}}."

DAR_FORMATO = f"Escribe a quién y cuánto: {P}dar @alguien 50 o {P}dar @alguien 3 diamante"
DAR_A_TI_MISMO = "Darte cosas a ti mismo no cambia nada. Bigotes lo ha comprobado."
DAR_A_BIGOTES = "Gracias, pero los gatos no usan esmeraldas. Con un pescado me apaño."
DAR_NO_TIENES = "No tienes tantas: {cosa}."
DAR_OK = "{de} le da {cosa} a {para}. ¡Qué generosidad!"


def tienda(titulos, mascotas, tienes: str) -> str:
    """Cada fila: (clave, nombre, precio, si ya lo tiene)."""

    def filas(articulos):
        return lista([(f"{nombre} ({clave})", "ya lo tienes" if comprado else f"{precio} esmeraldas")
                      for clave, nombre, precio, comprado in articulos])

    return bloque(
        seccion("Tienda de Bigotes"),
        "[B]Títulos (salen en tu perfil)",
        filas(titulos),
        "",
        "[B]Mascotas",
        filas(mascotas),
        "",
        f"Tienes {tienes} esmeraldas. Compra con {P}comprar y lo de entre paréntesis",
    )


COMPRAR_FORMATO = f"¿Qué quieres comprar? Mira la {P}tienda y escribe {P}comprar lobo"
COMPRAR_YA = "Ya tienes {nombre}."
COMPRAR_POBRE = "{nombre} cuesta {precio} esmeraldas y tienes {tienes}. ¡A minar!"
COMPRAR_TITULO = "¡Comprado! Desde ahora en tu perfil pone «{nombre}»."
COMPRAR_MASCOTA = f"¡Comprado! Tu nueva mascota: {{nombre}}. Llámala con {P}mascota."
QUITADO = "Hecho, quitado de tu perfil."
NO_LO_TIENES = f"No tienes eso. Mira lo que hay en la {P}tienda."
PUESTO = "Hecho: ahora llevas «{nombre}»."
SIN_MASCOTA = f"No tienes mascota. Hay varias en la {P}tienda."


def mis_titulos(titulos: list[str]) -> str:
    if not titulos:
        return f"No tienes títulos. Se compran en la {P}tienda."
    return bloque(
        seccion("Tus títulos"),
        *(f"{VIÑETA} {t}" for t in titulos),
        "",
        f"Ponte uno con {P}titulo y su nombre, o {P}titulo quitar",
    )


MERCADO_FORMATO = (f"Así: {P}mercado vender diamante 3 100 (3 diamantes por 100 esmeraldas), "
                   f"{P}mercado comprar 2 o {P}mercado quitar 2")
MERCADO_CARO = "Como mucho {maximo} esmeraldas por oferta."
MERCADO_LIMITE = f"Ya tienes {{maximo}} ofertas. Quita alguna con {P}mercado quitar y su número."
MERCADO_PUESTA = "Oferta #{numero} puesta: {cosa} por {precio} esmeraldas. Te aviso si alguien la compra."
MERCADO_NO_EXISTE = f"Esa oferta ya no está. Mira las que hay con {P}mercado"
MERCADO_NO_ES_TUYA = "Esa oferta no es tuya."
MERCADO_QUITADA = "Oferta retirada. Recuperas {cosa}."
MERCADO_PROPIA = "No puedes comprar tu propia oferta. Para retirarla: !mercado quitar y su número."
MERCADO_VENDIDA = "{comprador} compra {cosa} a {vendedor} por {precio} esmeraldas. ¡Trato hecho!"


def mercado(filas: list[tuple[str, str]]) -> str:
    return bloque(
        seccion("Mercado"),
        lista(filas) if filas else "No hay nada a la venta ahora mismo.",
        "",
        f"Compra con {P}mercado comprar y el número. Vende con {P}mercado vender",
    )


def misiones(filas: list[tuple[str, str]]) -> str:
    return bloque(
        seccion("Misiones de hoy"),
        lista(filas),
        "",
        "Se cumplen solas al hacerlas. Mañana, otras",
    )


#mantenimiento
MOTIVO_POR_DEFECTO = "unos ajustes"
MANTENIMIENTO_ERROR = "No he podido prepararlo todo para el mantenimiento. Sigo encendido."
MANTENIMIENTO_OK = "Avisado en {chats} chats. Me apago en unos segundos."
#va delante de la biografía mientras dura
BIOGRAFIA_MANTENIMIENTO = "[En mantenimiento: {motivo}. Vuelvo pronto]\n\n"
VUELTA_MANTENIMIENTO = bloque(
    "[CB]✦ ¡He vuelto! ✦",
    centrado("Ya terminó el mantenimiento. Escribe " + P + "ayuda para ver lo que sé hacer"),
)


def mantenimiento(motivo: str) -> str:
    return bloque(
        "[CB]✦ ᴍᴀɴᴛᴇɴɪᴍɪᴇɴᴛᴏ ✦",
        centrado(f"Me voy a echar una siesta de mantenimiento: {motivo}"),
        centrado("Volveré pronto. Mientras tanto, no respondo a los comandos"),
    )


#!config
CONFIG_ERROR = "Ahora mismo no puedo cambiar los ajustes."
CONFIG_NO_EXISTE = f"No conozco el ajuste «{{clave}}». Mira la lista con {P}config"
CONFIG_UNO = "{clave}: {valor}\n{descripcion}"
CONFIG_OK = "Hecho: {clave} ahora vale {valor}."
CONFIG_VALOR_MALO = "Ese valor no sirve para {clave}: tiene que ser {tipo}."
CONFIG_TIPOS = {
    "si-no": "si o no",
    "numero": "un número de 0 a 600",
    "enlace": "un enlace que empiece por https://",
    "zona": "una zona horaria como America/Bogota o Europe/Madrid",
}


def config_lista(filas: list[tuple[str, str, str]]) -> str:
    """(clave, valor, descripción) de cada ajuste."""
    return bloque(
        seccion("Ajustes de Bigotes"),
        *(f"{VIÑETA} {clave}: {valor}\n[I]   {descripcion}" for clave, valor, descripcion in filas),
        "",
        f"Cambia uno con {P}config y su nombre: {P}config despedida si",
    )


#eventos de la comunidad
EVENTO_FORMATO = (f"Así: {P}evento 5/12 18:00 Torneo de construcción (fecha, hora y título; "
                  f"hasta 80 letras). Para cancelarlo: {P}evento borrar y su número")
EVENTO_NO_EXISTE = f"No encuentro ese evento. Mira los números con {P}eventos"
EVENTO_LLENO = "Ya hay {maximo} eventos por delante. Cancela alguno antes de crear otro."
EVENTOS_VACIO = "No hay eventos a la vista. ¡Pídele al staff que organice uno!"
VOY_CUAL = f"¿A qué evento? Mira los números con {P}eventos y escribe {P}voy y el número"
VOY_YA = "Ya estabas apuntado/a a {titulo}."
VOY_OK = "¡Apuntado/a a {titulo}! Es el {cuando}. Ya vais {total}. Te aviso antes de que empiece."
NOVOY_NO = "No estabas apuntado/a a {titulo}."
NOVOY_OK = "Hecho, ya no estás en {titulo}."


def evento_creado(numero: int, titulo: str, cuando: str) -> str:
    return bloque(
        encabezado("¡Nuevo evento!", cuando),
        "",
        f"[CB]{titulo}",
        "",
        centrado(f"Apúntate con {P}voy {numero}"),
        centrado("Avisaré un día antes, una hora antes y al empezar"),
        cierre(),
    )


def lista_eventos(filas: list[tuple[int, str, str, int]]) -> str:
    """(número, título, cuándo, apuntados) de cada evento."""
    return bloque(
        seccion("Próximos eventos"),
        *(f"{VIÑETA} #{n} {titulo}\n[I]   {cuando} · {apuntados} apuntados" for n, titulo, cuando, apuntados in filas),
        "",
        f"Apúntate con {P}voy y el número",
    )


def _menciones(nombres: list[str]) -> str:
    return " ".join(mencion(n) for n in nombres)


def aviso_evento(nivel: int, numero: int, titulo: str, cuando: str, nombres: list[str]) -> str:
    cabeceras = {1: "Mañana hay evento", 2: "¡En una hora empieza!", 3: "¡Empieza ya!"}
    return bloque(
        f"[CB]✦ {versalitas(cabeceras[nivel])} ✦",
        f"[CB]{titulo}",
        centrado(cuando) if nivel < 3 else centrado("¡Todos al evento!"),
        *(["", centrado(_menciones(nombres))] if nombres else []),
        *([centrado(f"¿Te apuntas? {P}voy {numero}")] if nivel < 3 else []),
    )


def evento_cancelado(titulo: str, nombres: list[str]) -> str:
    return bloque(
        f"[CB]✦ {versalitas('Evento cancelado')} ✦",
        f"[C]{titulo}",
        *([centrado(_menciones(nombres))] if nombres else []),
        centrado("Lo siento, otra vez será. Bigotes se queda con el pastel."),
    )
