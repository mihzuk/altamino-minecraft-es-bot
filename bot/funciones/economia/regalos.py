"""El límite de lo que cada uno puede regalar al día con !dar (reglas_economia.MAX_REGALO_AL_DIA).

Existe para que no se puedan pasar esmeraldas (o materiales valiosos) de cuentas secundarias a
la principal. Se cuenta en esmeraldas: los materiales, por lo que valen al venderlos.
"""

from bot.funciones.economia.reglas_economia import MAX_REGALO_AL_DIA


def regalado_hoy(db, com_id, user_id: str, dia: str) -> int:
    fila = db.fila("SELECT valor FROM regalado WHERE com_id = ? AND user_id = ? AND dia = ?",
                   (str(com_id), user_id, dia))
    return fila["valor"] if fila else 0


def queda(db, com_id, user_id: str, dia: str) -> int:
    """Lo que aún puede regalar hoy."""
    return max(0, MAX_REGALO_AL_DIA - regalado_hoy(db, com_id, user_id, dia))


def apuntar(db, com_id, user_id: str, dia: str, valor: int) -> None:
    db.ejecutar("INSERT INTO regalado (com_id, user_id, dia, valor) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (com_id, user_id, dia) DO UPDATE SET valor = valor + excluded.valor",
                (str(com_id), user_id, dia, valor))
