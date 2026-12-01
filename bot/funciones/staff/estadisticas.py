"""Las estadísticas de la comunidad para el staff (!estadisticas): cómo va esta semana comparada
con la anterior, cuándo hay más gente y cómo van la economía y los juegos.

Todo sale de lo que el bot ya guarda (actividad por semana y por hora, miembros nuevos,
esmeraldas, jefes, colección, clanes): aquí solo se consulta."""

from dataclasses import dataclass
from datetime import timedelta

from bot.funciones.eventos import resumen
from bot.nucleo import tiempo


@dataclass(frozen=True)
class Estadisticas:
    mensajes: int
    mensajes_antes: int
    personas: int
    personas_antes: int
    nuevos: int
    #la hora con más mensajes esta semana (None si no hay ninguno) y cuántos
    hora_punta: int | None
    #(nick, mensajes) de los más activos de la semana
    activos: list[tuple[str | None, int]]
    esmeraldas: int
    jefes_vencidos: int
    jefes_escapados: int
    mobs: int
    clanes: int

    @staticmethod
    def cambio(ahora: int, antes: int) -> int | None:
        """Cuánto ha subido o bajado, en % (None si antes no había nada con que comparar)."""
        return round((ahora - antes) * 100 / antes) if antes else None


def _semana_pasada() -> str:
    return resumen.semana(tiempo.hoy() - timedelta(days=7))


def _actividad(db, com_id, semana: str) -> tuple[int, int]:
    fila = db.fila("SELECT COALESCE(SUM(mensajes), 0) AS m, COUNT(*) AS p FROM actividad_semanal "
                   "WHERE com_id = ? AND semana = ? AND mensajes > 0", (str(com_id), semana))
    return fila["m"], fila["p"]


def _n(db, sql: str, parametros: tuple) -> int:
    return db.fila(sql, parametros)["n"] or 0


def calcular(db, com_id) -> Estadisticas:
    com = str(com_id)
    esta = resumen.semana()
    mensajes, personas = _actividad(db, com, esta)
    mensajes_antes, personas_antes = _actividad(db, com, _semana_pasada())
    punta = db.fila("SELECT hora, mensajes FROM actividad_horas WHERE com_id = ? AND semana = ? "
                    "ORDER BY mensajes DESC, hora LIMIT 1", (com, esta))
    activos = db.filas("SELECT nickname, mensajes FROM actividad_semanal WHERE com_id = ? AND semana = ? "
                       "ORDER BY mensajes DESC LIMIT 3", (com, esta))
    desde = resumen.inicio_de_semana()
    return Estadisticas(
        mensajes=mensajes, mensajes_antes=mensajes_antes, personas=personas, personas_antes=personas_antes,
        nuevos=_n(db, "SELECT COUNT(*) AS n FROM miembros_vistos WHERE com_id = ? AND visto >= ?", (com, desde)),
        hora_punta=punta["hora"] if punta else None,
        activos=[(f["nickname"], f["mensajes"]) for f in activos],
        esmeraldas=_n(db, "SELECT SUM(esmeraldas) AS n FROM usuarios WHERE com_id = ?", (com,)),
        jefes_vencidos=_n(db, "SELECT COUNT(*) AS n FROM jefes WHERE com_id = ? AND aparece >= ? AND estado = 'vencido'",
                          (com, desde)),
        jefes_escapados=_n(db, "SELECT COUNT(*) AS n FROM jefes WHERE com_id = ? AND aparece >= ? AND estado = 'escapado'",
                           (com, desde)),
        mobs=_n(db, "SELECT SUM(cantidad + brillantes) AS n FROM coleccion WHERE com_id = ?", (com,)),
        clanes=_n(db, "SELECT COUNT(*) AS n FROM clanes WHERE com_id = ?", (com,)),
    )
