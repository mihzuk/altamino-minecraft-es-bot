"""Duelo por turnos: cada jugador escribe atacar, defender o curar. Gana quien deja al otro sin
vida. Las herramientas crafteadas en la economía dan ventaja (más daño y mejor defensa)."""

import random

from bot.funciones.mesa.partidas.base import Jugada, Partida

VIDA = 20
CURAS = 2
ACCIONES = {"atacar": "atacar", "ataco": "atacar", "a": "atacar",
            "defender": "defender", "defiendo": "defender", "d": "defender",
            "curar": "curar", "curo": "curar", "c": "curar"}


class Duelo(Partida):
    clave = "duelo"
    nombre = "Duelo"
    como_mover = "escribe atacar, defender o curar"

    def __init__(self, *args, azar: random.Random | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self._azar = azar or random.Random()
        self.vida = [VIDA, VIDA]
        self.curas = [CURAS, CURAS]
        self.defendiendo = [False, False]
        #daño extra de cada jugador por sus herramientas (lo pone preparar)
        self.extra = [0, 0]
        self.relato = ""

    def preparar(self, db, com_id) -> None:
        """Cada herramienta crafteada suma 1 de daño, hasta 3."""
        for i, jugador in enumerate(self.jugadores):
            self.extra[i] = min(3, len(db.herramientas(com_id, jugador.user_id)))

    def leer(self, texto: str):
        return ACCIONES.get(texto.strip().lower())

    def aplicar(self, accion: str) -> Jugada:
        yo, rival = self.turno, 1 - self.turno
        nombre = self.jugadores[yo].nick or "aventurero"
        if accion == "curar":
            if not self.curas[yo]:
                return Jugada(False, "Ya no te quedan pociones de curación.")
            cura = self._azar.randint(3, 6)
            self.curas[yo] -= 1
            self.vida[yo] = min(VIDA, self.vida[yo] + cura)
            self.relato = f"{nombre} se bebe una poción y recupera {cura} de vida."
        elif accion == "defender":
            self.defendiendo[yo] = True
            self.relato = f"{nombre} levanta el escudo."
        else:
            dano = self._azar.randint(2, 6) + self.extra[yo]
            critico = self._azar.random() < 0.1
            if critico:
                dano *= 2
            if self.defendiendo[rival]:
                dano //= 2
                self.defendiendo[rival] = False
            self.vida[rival] = max(0, self.vida[rival] - dano)
            self.relato = f"{nombre} ataca{' con un golpe crítico' if critico else ''} y quita {dano} de vida."
        #la defensa dura hasta el siguiente ataque del rival, pero solo un turno
        if accion != "defender":
            self.defendiendo[yo] = False
        if self.vida[rival] <= 0:
            return Jugada(True, terminada=True, ganador=self.jugadores[yo])
        return Jugada(True)

    def tablero(self) -> str:
        lineas = []
        if self.relato:
            lineas.append(f"[CI]{self.relato}")
        for i, jugador in enumerate(self.jugadores):
            corazones = round(self.vida[i] / VIDA * 10)
            escudo = " · con escudo" if self.defendiendo[i] else ""
            lineas.append(f"[C]{jugador.nick or 'aventurero'}: {'♥' * corazones}{'♡' * (10 - corazones)} "
                          f"{self.vida[i]}/{VIDA} · pociones: {self.curas[i]}{escudo}")
        return "\n".join(lineas)
