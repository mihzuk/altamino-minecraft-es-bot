"""Encuestas, sorteos, recordatorios y eventos de la comunidad."""

from bot.dibujo.estilo import (
    VIÑETA,
    bloque,
    centrado,
    cierre,
    encabezado,
    lista,
    mencion,
    seccion,
    versalitas,
)
from bot.textos.base import P

#encuestas
ENCUESTA_FORMATO = bloque(
    seccion("Cómo hacer una encuesta"),
    f"Escribe {P}encuesta, la pregunta y de 2 a 6 opciones, separadas con /",
    f"Por ejemplo: {P}encuesta ¿Mejor estación? / Primavera / Verano / Invierno",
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
        "[CB]୨ ʀᴇᴄᴏʀᴅᴀᴛᴏʀɪᴏ ୧",
        centrado(f"{mencion(nombre)}, me pediste que te recordara:"),
        "[CB]" + texto,
        cierre(),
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
        f"[CB]୨ {versalitas(cabeceras[nivel])} ୧",
        f"[CB]{titulo}",
        centrado(cuando) if nivel < 3 else centrado("¡Todos al evento!"),
        *(["", centrado(_menciones(nombres))] if nombres else []),
        *([centrado(f"¿Te apuntas? {P}voy {numero}")] if nivel < 3 else []),
    )


def evento_cancelado(titulo: str, nombres: list[str]) -> str:
    return bloque(
        f"[CB]୨ {versalitas('Evento cancelado')} ୧",
        f"[C]{titulo}",
        *([centrado(_menciones(nombres))] if nombres else []),
        centrado("Lo siento, otra vez será. Bigotes se queda con el pastel."),
    )


#resumen semanal
TITULO_RESUMEN = "Resumen de la semana"
SUBTITULO_RESUMEN = "los más activos de esta semana"
RESUMEN_VACIO = "Esta semana aún no ha pasado nada que resumir. ¡A escribir!"
RESUMEN_AQUI = "Hecho: cada domingo por la tarde publicaré aquí el resumen de la semana."
RESUMEN_QUITADO = "Hecho: ya no publico el resumen de la semana."


def resumen_semanal(activos: list[tuple[str, int]], mensajes: int, nuevos: int,
                    cumples: list[tuple[str, str]], ricos: list[tuple[str, int]]) -> str:
    return bloque(
        encabezado("Resumen de la semana", f"{mensajes} mensajes · {nuevos} miembros nuevos"),
        *(["", seccion("Los más activos"), *(f"{i}. {n} — {m} mensajes" for i, (n, m) in enumerate(activos, 1))]
          if activos else []),
        *(["", seccion("Cumpleaños que vienen"), *(f"{VIÑETA} {n} — {c}" for n, c in cumples)] if cumples else []),
        *(["", seccion("Los más ricos"), *(f"{VIÑETA} {n} — {e} esmeraldas" for n, e in ricos)] if ricos else []),
        "",
        centrado("¡Gracias por otra semana genial! ᓚᘏᗢ"),
    )


#reto semanal de construcción
RETO_SIN_CHAT = f"No hay reto semanal en esta comunidad. El staff puede empezarlo con {P}desafio aquí."
RETO_ESPERA = "El reto de esta semana empieza hoy a las 10:00. ¡Ve preparando tus ideas!"
RETO_AQUI = "Hecho: cada lunes propondré aquí un reto de construcción."
RETO_QUITADO = "Hecho: ya no hay reto semanal. Lo que estaba en marcha se queda sin premio."
RETO_TEMA_OK = "Hecho: el tema de esta semana ahora es «{tema}»."
RETO_ENTREGAR_FORMATO = (f"Entrega con el enlace a tu blog o a la foto de tu construcción: "
                         f"{P}entregar http://aminoapps.com/p/...")
RETO_ENTREGA_NUEVA = (f"¡Entregado, {{nombre}}! Eres la entrega número {{numero}}. Para cambiarla, vuelve a "
                      f"usar {P}entregar.")
RETO_ENTREGA_CAMBIADA = "Hecho, {nombre}: he cambiado tu entrega por el enlace nuevo."
RETO_ENTREGAS_CERRADAS = f"Las entregas ya se cerraron: ahora toca votar con {P}votarreto y el número."
RETO_VOTAR_FORMATO = f"Vota con el número de la entrega: {P}votarreto 2. Las ves con {P}entregas."
RETO_VOTO_ANTES = "La votación empieza el sábado. Hasta entonces, ¡a construir!"
RETO_VOTO_NO_EXISTE = f"No hay ninguna entrega con ese número. Míralas con {P}entregas."
RETO_VOTO_PROPIO = "No vale votarte a ti mismo/a, miau."
RETO_VOTO_OK = "¡Voto para {nombre}! Puedes cambiarlo hasta el lunes."
RETO_SIN_ENTREGAS = f"Aún no hay entregas. ¡Sé la primera persona con {P}entregar!"


def reto_semanal(tema: str, fase: str, falta: str, entregas: int, premio: int) -> str:
    if fase == "entregas":
        como = f"Entrega con {P}entregar y el enlace a tu blog o foto. Las entregas cierran en {falta}."
    else:
        como = f"¡Toca votar! Mira las entregas con {P}entregas y vota con {P}votarreto 2. Quedan {falta}."
    return bloque(
        seccion("Reto de construcción"),
        centrado(f"[B]{tema}"),
        "",
        como,
        f"Entregas: {entregas} · Premio: {premio} esmeraldas y el título «Arquitecto de la semana»",
    )


def reto_nuevo(tema: str, premio: int) -> str:
    return bloque(
        seccion("Nuevo reto de construcción"),
        centrado(f"[B]{tema}"),
        "",
        f"Construye algo con este tema y entrégalo hasta el viernes con {P}entregar y el enlace a tu blog o foto.",
        f"El fin de semana se vota con {P}votarreto. Quien gane se lleva {premio} esmeraldas y el título "
        "«Arquitecto de la semana». Y todo el que participe gana algo. ¡Suerte!",
    )


def entregas_reto(tema: str, filas: list[tuple[int, str, str, int]], con_votos: bool) -> str:
    """Cada fila: (número, nombre, enlace, votos)."""
    return bloque(
        seccion(f"Entregas: {tema}"),
        *(f"[B]{numero}. {nombre}" + (f" · {votos} votos" if con_votos else "") + f"\n{enlace}"
          for numero, nombre, enlace, votos in filas),
    )


def resultado_reto(tema: str, ganadores: list[tuple[str, int]], participantes: int, premio: int,
                   premio_participar: int) -> str:
    """ganadores: (nombre con mención, votos)."""
    if not participantes:
        return bloque(seccion(f"Fin del reto: {tema}"), "Esta vez nadie entregó nada. ¡A ver la próxima!")
    if not ganadores:
        texto = f"Nadie votó, así que no hay ganador. Las {participantes} entregas ganan {premio_participar} esmeraldas."
        return bloque(seccion(f"Fin del reto: {tema}"), texto)
    quienes = " y ".join(n for n, _ in ganadores)
    votos = ganadores[0][1]
    return bloque(
        seccion(f"Fin del reto: {tema}"),
        centrado(f"¡Gana {quienes} con {votos} votos!"),
        "",
        f"Se lleva {premio} esmeraldas y el título «Arquitecto de la semana» (póntelo con {P}titulo arquitecto). "
        f"El resto de participantes gana {premio_participar} esmeraldas. ¡Gracias por construir!",
    )


#el dato curioso
DATO_AQUI = "Hecho: cada día a mediodía publicaré aquí un dato curioso del tema de la comunidad."
DATO_QUITADO = "Hecho: ya no publico el dato del día."


def dato(texto: str, del_dia: bool = False) -> str:
    return bloque(seccion("Dato del día" if del_dia else "¿Sabías que...?"), texto)
