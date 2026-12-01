"""Jefes comunitarios: !jefe, !atacar y los anuncios (aparece, resumen de golpes, victoria, huida)."""

from bot.dibujo.estilo import VIÑETA, bloque, centrado
from bot.textos.base import P

#la tarjeta
TITULO_APARECE = "¡Ha aparecido un jefe!"
TITULO_VENCIDO = "¡Vencido!"
PIE_TARJETA_JEFE = f"Tenéis {{minutos}} minutos: ¡{P}atacar!"
DANO = "{dano} de daño"


def barra_vida(vida: int, vida_max: int, largo: int = 10) -> str:
    """▰▰▰▱▱▱▱▱▱▱ 30 %"""
    parte = vida / vida_max if vida_max else 0
    llenos = min(largo, max(1 if vida > 0 else 0, round(parte * largo)))
    return "▰" * llenos + "▱" * (largo - llenos) + f" {round(parte * 100)} %"


def aparicion_jefe(frase: str, jefe: str, vida: str, minutos: int) -> str:
    return bloque(
        "[CB]⚔ ¡ᴊᴇꜰᴇ ᴀ ʟᴀ ᴠɪꜱᴛᴀ! ⚔",
        centrado(frase),
        f"[CB]{jefe} · {vida} de vida",
        centrado(f"Tenéis {minutos} minutos. ¡Todos a {P}atacar!"),
        f"[CI]Las espadas pegan más fuerte y el escudo para sus golpes ({P}recetas).",
    )


PIE_APARECE = f"[CB]⚔ ¡ᴊᴇꜰᴇ ᴀ ʟᴀ ᴠɪꜱᴛᴀ! ⚔\n[C]{{frase}}\n[C]¡Todos a {P}atacar!"


def resumen_jefe(jefe: str, golpes: list[tuple[str, int, bool]], mas: int, barra_: str, minutos: int,
                 contraataque: tuple[str, list[str], list[str]] | None, aturdido: str) -> str:
    """golpes: (nombre, daño, crítico). contraataque: (frase, aturdidos, los que lo pararon)."""
    lineas = []
    if golpes:
        partes = [f"{n} {d}" + (" (¡crítico!)" if c else "") for n, d, c in golpes]
        if mas:
            partes.append(f"y {mas} más")
        lineas.append("⚔ " + " · ".join(partes))
    if contraataque is not None:
        frase, aturdidos, parados = contraataque
        texto = f"💥 {frase}"
        if aturdidos:
            texto += f": {_y(aturdidos)} {'queda aturdido/a' if len(aturdidos) == 1 else 'quedan aturdidos'} {aturdido}"
        if parados:
            texto += f". {_y(parados)} {'lo para' if len(parados) == 1 else 'lo paran'} con el escudo"
        lineas.append(texto + ".")
    lineas.append(f"[C]{jefe} {barra_} · {minutos} min")
    return bloque(*lineas)


def _y(nombres: list[str]) -> str:
    return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]


def victoria_jefe(jefe: str, frase: str, filas: list[tuple[str, str, str]], golpe_final: str, mejor: str,
                  extra_final: int, extra_mejor: int) -> str:
    """filas: (nombre, daño, esmeraldas), de más a menos daño."""
    return bloque(
        f"[CB]୨ ¡{jefe} vencido! ୧",
        centrado(frase),
        "",
        "[B]Premios",
        *(f"{VIÑETA} {n} — {d} de daño · +{e} esmeraldas" for n, d, e in filas),
        "",
        f"Golpe final: {golpe_final} (+{extra_final}) · Más daño: {mejor} (+{extra_mejor})",
    )


PIE_VICTORIA = "[CB]୨ ¡{jefe} vencido! ୧\n[C]{personas} valientes se reparten el botín."
JEFE_MOB = "\n¡Y {nombre} se encuentra un {mob} ({rareza}) entre los restos! Ya está en su colección."
#lo que se gana al vencer a cada jefe, además de las esmeraldas
JEFE_EXCLUSIVOS = {
    "dragon": f"\n[CB]¡Todos ganáis el título «Vencedor del dragón» y el marco del dragón! ({P}titulo, {P}marco)",
}


def huida_jefe(frase: str, luchadores: int) -> str:
    if not luchadores:
        return bloque(centrado(frase), "[CI]Nadie se atrevió a atacarle... ¡La próxima vez!")
    return bloque(centrado(frase), f"[CI]Se escapó con vida: {luchadores} lo intentaron, pero no fue suficiente.")


def estado_jefe(jefe: str, barra_: str, minutos: int, mejores: list[tuple[str, str]]) -> str:
    return bloque(
        f"[CB]⚔ {jefe}",
        centrado(f"{barra_} · quedan {minutos} min"),
        *(f"{VIÑETA} {n} — {d} de daño" for n, d in mejores),
        centrado(f"¡A por él con {P}atacar!"),
    )


JEFE_NINGUNO = "Ahora mismo no hay ningún jefe por aquí. Cuando el chat se anima, a veces aparece uno..."
JEFE_SIN_CHAT = f"Los jefes aún no tienen chat. El staff lo elige con {P}jefe aquí."
JEFES_AQUI = "Hecho: los jefes aparecerán en este chat cuando haya ambiente (hasta {maximo} al día)."
JEFES_QUITADO = "Hecho: ya no aparecen jefes solos."
JEFE_YA_HAY = f"Ya hay un jefe en este chat. ¡A {P}atacar!"
JEFE_NO_EXISTE = "No conozco a ese jefe. Los que hay: {jefes}."
ATACAR_NADA = "No hay ningún jefe aquí. Guarda la espada... por ahora."
ATACAR_CANSADO = "Recupera el aliento: puedes volver a atacar en {cuando}."
ATACAR_ATURDIDO = "¡Estás aturdido/a! Podrás atacar otra vez en {cuando}."
