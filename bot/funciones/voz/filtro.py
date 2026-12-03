"""Lo que Bigotes no dice en voz alta: groserías, insultos y enlaces.

Una nota de voz la oye todo el chat y queda a nombre de Bigotes: si dijera groserías, a quien
podrían sancionar o banear es a él. Por eso, antes de hablar, el texto pasa por:
- la lista de abajo (siempre, aunque el automod esté apagado),
- las palabras prohibidas de la comunidad (las de !filtro),
- y no lee enlaces.

Se compara con la misma limpieza que el automod (sin tildes, sin disfraces como «put4» y sin
letras repetidas), y también se juntan las letras sueltas («p u t a»). Las palabras que en
español también significan otra cosa (pera, cono, pola...) se han dejado fuera adrede para no
callar mensajes normales.
"""

from bot.funciones.moderacion import moderacion

#groserías, insultos y frases peligrosas en el español de varios países
GROSERIAS = (
    "puta", "puto", "putas", "putos", "putita", "putito", "hijueputa", "hijoputa", "hijo de puta",
    "hpta", "hdp", "ptm", "ctm", "conchetumare", "conchatumadre", "concha de tu madre",
    "malparido", "malparida", "gonorrea", "pendejo", "pendeja", "pendejos", "verga", "vergas",
    "chingar", "chinga", "chingada", "chingado", "chingate", "culero", "culera", "cabron", "cabrona",
    "cabrones", "mierda", "mierdas", "joder", "jodete", "carajo", "marica", "maricon", "maricones",
    "maricona", "joto", "zorra", "zorras", "culo", "culiao", "culiado", "mamaguevo", "mamahuevo",
    "mamon", "pajero", "pajera", "follar", "pene", "porno", "violar", "violacion", "nazi", "sudaca",
    "retrasado", "retrasada", "subnormal", "mongolico", "mongolica", "estupido", "estupida",
    "idiota", "idiotas", "imbecil", "imbeciles", "suicidate", "matate", "kys",
)


def _letras_sueltas_juntas(texto: str) -> str:
    """«p u t a» -> «puta»: junta las letras sueltas seguidas (lo demás queda igual)."""
    palabras, juntas, resultado = moderacion.palabras_de(texto), [], []
    for palabra in [*palabras, ""]:
        if len(palabra) == 1:
            juntas.append(palabra)
            continue
        if len(juntas) > 1:
            resultado.append("".join(juntas))
        elif juntas:
            resultado.append(juntas[0])
        juntas = []
        if palabra:
            resultado.append(palabra)
    return " ".join(resultado)


def que_no_dice(texto: str, prohibidas: list[str]) -> str | None:
    """Lo que impide decir el texto en voz alta (la grosería, la palabra prohibida o el sitio
    enlazado), o None si se puede decir."""
    if sitio := next(iter(moderacion.sitios_enlazados(texto)), None):
        return sitio
    lista = [*GROSERIAS, *prohibidas]
    return moderacion.palabra_prohibida(texto, lista) or moderacion.palabra_prohibida(
        _letras_sueltas_juntas(texto), lista)
