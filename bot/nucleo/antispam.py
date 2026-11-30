"""Límite anti-spam: cada usuario tiene que esperar un poco entre comando y comando."""

import time


class Limitador:
    def __init__(self, espera: float, reloj=None):
        self.espera = espera
        #el reloj se puede cambiar en las pruebas para no tener que esperar de verdad
        self._reloj = reloj or time.monotonic
        self._ultimo: dict[tuple, float] = {}

    def permitir(self, *clave) -> bool:
        """True si la clave (por ejemplo chat + usuario) puede usar el bot ahora."""
        ahora = self._reloj()
        ultimo = self._ultimo.get(clave)
        if ultimo is not None and ahora - ultimo < self.espera:
            return False
        self._ultimo[clave] = ahora
        #limpio las entradas viejas para que la memoria no crezca para siempre
        if len(self._ultimo) > 1000:
            self._ultimo = {k: t for k, t in self._ultimo.items() if ahora - t < self.espera}
        return True
