"""Expediciones: una aventura de texto con decisiones. Con !expedicion mina (o nether, o end) te
tocan unos encuentros al azar; en cada uno eliges a o b con !elegir. Lo que encuentras se guarda
en el botín y se entrega al volver. Algunas decisiones salen mal y te hacen volver antes: entonces
solo te quedas con la mitad del botín.

El contenido (zonas, encuentros, opciones y resultados) está en bot/datos/temas/minecraft/expediciones.json. Para
ir al Nether o al End hace falta una buena espada. Los mobs que te cruzas van directos a tu
colección (no se pierden aunque tengas que volver).
"""

import json
import random
from dataclasses import dataclass, field
from functools import cache

from bot import datos
from bot.funciones.coleccion import coleccion
from bot.funciones.economia import reglas_economia
from bot.nucleo.aleatorio import generador

ENCUENTROS = 3
LETRAS = "ab"


@dataclass(frozen=True)
class Zona:
    clave: str
    nombre: str
    #la herramienta que hace falta para ir (None: cualquiera puede)
    requisito: str | None
    horas: float
    encuentros: tuple[dict, ...]


@cache
def zonas() -> dict[str, Zona]:
    return {clave: Zona(clave, z["nombre"], z["requisito"], z["horas"], tuple(z["encuentros"]))
            for clave, z in datos.cargar("expediciones")["zonas"].items()}


def buscar(texto: str) -> Zona | None:
    return zonas().get(coleccion.normalizar(texto))


@dataclass
class Botin:
    esmeraldas: int = 0
    materiales: dict[str, int] = field(default_factory=dict)

    def vacio(self) -> bool:
        return not self.esmeraldas and not self.materiales

    def mitad(self) -> "Botin":
        return Botin(self.esmeraldas // 2, {m: c // 2 for m, c in self.materiales.items() if c // 2})


@dataclass(frozen=True)
class EnCurso:
    zona: Zona
    paso: int
    encuentro: dict
    botin: Botin


@dataclass(frozen=True)
class NoPuede:
    #"espera" (segundos en cuanto), "requisito" (la herramienta) o "en_curso"
    motivo: str
    segundos: int = 0
    requisito: str | None = None


def _leer(db, com_id, user_id: str) -> EnCurso | None:
    fila = db.fila("SELECT * FROM expediciones WHERE com_id = ? AND user_id = ?", (str(com_id), user_id))
    if fila is None or fila["zona"] not in zonas():
        return None
    zona = zonas()[fila["zona"]]
    indices = json.loads(fila["encuentros"])
    botin = json.loads(fila["botin"])
    return EnCurso(zona, fila["paso"], zona.encuentros[indices[fila["paso"]]],
                   Botin(botin.get("esmeraldas", 0), botin.get("materiales", {})))


def actual(db, com_id, user_id: str) -> EnCurso | None:
    return _leer(db, com_id, user_id)


def empezar(db, com_id, user_id: str, zona: Zona, herramientas: set[str],
            azar: random.Random | None = None) -> EnCurso | NoPuede:
    azar = generador(azar)
    if _leer(db, com_id, user_id) is not None:
        return NoPuede("en_curso")
    if zona.requisito and zona.requisito not in herramientas:
        return NoPuede("requisito", requisito=zona.requisito)
    ahora = db.ahora()
    hasta = db.espera(com_id, user_id, f"expedicion_{zona.clave}")
    if hasta > ahora:
        return NoPuede("espera", segundos=hasta - ahora)
    indices = azar.sample(range(len(zona.encuentros)), min(ENCUENTROS, len(zona.encuentros)))
    db.ejecutar("INSERT INTO expediciones (com_id, user_id, zona, encuentros) VALUES (?, ?, ?, ?)",
                (str(com_id), user_id, zona.clave, json.dumps(indices)))
    db.poner_espera(com_id, user_id, f"expedicion_{zona.clave}", ahora + round(zona.horas * 3600))
    en_curso = _leer(db, com_id, user_id)
    #se acaba de guardar: tiene que estar
    assert en_curso is not None
    return en_curso


@dataclass(frozen=True)
class Resultado:
    texto: str
    #lo que se ha ganado en este encuentro
    esmeraldas: int = 0
    materiales: dict[str, int] = field(default_factory=dict)
    mob: coleccion.Hallazgo | None = None
    #si se acaba la expedición: con todo el botín (terminada) o con la mitad (huida)
    terminada: bool = False
    huida: bool = False
    #lo que se entrega al volver
    entregado: Botin | None = None
    #el siguiente encuentro, si sigue
    siguiente: EnCurso | None = None


def elegir(db, com_id, user_id: str, nickname: str | None, letra: str,
           azar: random.Random | None = None) -> Resultado | None:
    """Elige una opción del encuentro de ahora. None si no tiene expedición o la letra no vale."""
    azar = generador(azar)
    estado = _leer(db, com_id, user_id)
    letra = letra.lower().strip()
    if estado is None or letra not in LETRAS[:len(estado.encuentro["opciones"])]:
        return None
    opcion = estado.encuentro["opciones"][LETRAS.index(letra)]
    resultado = azar.choices(opcion["resultados"], weights=[r["peso"] for r in opcion["resultados"]])[0]
    premio = resultado["premio"]
    botin = estado.botin
    ganado_esm, ganado_mat, mob = premio.get("esmeraldas", 0), {}, None
    botin.esmeraldas += ganado_esm
    if "material" in premio:
        cantidad = azar.randint(premio["min"], premio["max"])
        ganado_mat = {premio["material"]: cantidad}
        botin.materiales[premio["material"]] = botin.materiales.get(premio["material"], 0) + cantidad
    if "mob" in premio:
        encontrado, brillante = coleccion.tirar_de(premio["mob"], azar)
        mob = coleccion.guardar(db, com_id, user_id, encontrado, brillante)
    huida = bool(premio.get("huida"))
    terminada = huida or estado.paso + 1 >= ENCUENTROS
    if terminada:
        entregado = botin.mitad() if huida else botin
        db.ejecutar("DELETE FROM expediciones WHERE com_id = ? AND user_id = ?", (str(com_id), user_id))
        if entregado.esmeraldas:
            db.pagar_esmeraldas(com_id, user_id, nickname, entregado.esmeraldas)
        if entregado.materiales:
            db.guardar_materiales(com_id, user_id, entregado.materiales)
        return Resultado(resultado["texto"], ganado_esm, ganado_mat, mob, True, huida, entregado)
    db.ejecutar("UPDATE expediciones SET paso = paso + 1, botin = ? WHERE com_id = ? AND user_id = ?",
                (json.dumps({"esmeraldas": botin.esmeraldas, "materiales": botin.materiales}), str(com_id), user_id))
    return Resultado(resultado["texto"], ganado_esm, ganado_mat, mob, siguiente=_leer(db, com_id, user_id))


def describir(botin: Botin) -> str:
    partes = [f"{botin.esmeraldas} esmeraldas"] if botin.esmeraldas else []
    if botin.materiales:
        partes.append(reglas_economia.describir(botin.materiales))
    return " y ".join(partes) or "nada"
