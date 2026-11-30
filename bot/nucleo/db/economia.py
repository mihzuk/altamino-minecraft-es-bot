"""Economía: esmeraldas, inventario, herramientas, tienda, mercado, misiones y !diario."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Oferta:
    id: int
    com_id: str
    vendedor_id: str
    vendedor_nick: str | None
    material: str
    cantidad: int
    precio: int
    creada: int


class _VentaImposible(Exception):
    """Para deshacer una venta a medias."""


class ConsultasEconomia:
    """Esmeraldas, inventario, tienda, mercado y misiones."""

    #economía

    def _sumar_esmeraldas(self, com_id, user_id: str, nickname: str | None, cantidad: int) -> None:
        #sin "with": se llama dentro de otra operación, para que todo vaya junto
        ahora = int(self._reloj())
        self._con.execute(
            """
            INSERT INTO usuarios (com_id, user_id, nickname, primera_vez, ultimo_mensaje,
                                  mensajes, esmeraldas)
            VALUES (?, ?, ?, ?, ?, 0, ?)
            ON CONFLICT (com_id, user_id) DO UPDATE SET
                esmeraldas = usuarios.esmeraldas + excluded.esmeraldas
            """,
            (str(com_id), user_id, nickname, ahora, ahora, cantidad),
        )

    def esmeraldas(self, com_id, user_id: str) -> int:
        usuario = self.usuario(com_id, user_id)
        return usuario.esmeraldas if usuario else 0

    def inventario(self, com_id, user_id: str) -> dict[str, int]:
        filas = self._con.execute(
            "SELECT material, cantidad FROM inventario WHERE com_id = ? AND user_id = ? "
            "AND cantidad > 0 ORDER BY material",
            (str(com_id), user_id),
        ).fetchall()
        return {f["material"]: f["cantidad"] for f in filas}

    def guardar_materiales(self, com_id, user_id: str, cosas: dict[str, int]) -> None:
        with self._con:
            self._poner_materiales(com_id, user_id, cosas)

    def vender(self, com_id, user_id: str, nickname: str | None,
               ventas: dict[str, tuple[int, int]]) -> int | None:
        """Vende materiales: {material: (cantidad, precio)}. Devuelve las esmeraldas ganadas,
        o None si no tiene tantos (entonces no se vende nada)."""
        total = sum(cantidad * precio for cantidad, precio in ventas.values())

        def operacion():
            for material, (cantidad, _) in ventas.items():
                self._quitar_material(com_id, user_id, material, cantidad)
            self._sumar_esmeraldas(com_id, user_id, nickname, total)

        return total if self._todo_o_nada(operacion) else None

    def _quitar_material(self, com_id, user_id: str, material: str, cantidad: int) -> None:
        #dentro de un "with": si no tiene tantos, la excepción lo deshace todo
        cursor = self._con.execute(
            "UPDATE inventario SET cantidad = cantidad - ? "
            "WHERE com_id = ? AND user_id = ? AND material = ? AND cantidad >= ?",
            (cantidad, str(com_id), user_id, material, cantidad),
        )
        if cursor.rowcount != 1:
            raise _VentaImposible

    def _quitar_esmeraldas(self, com_id, user_id: str, cantidad: int) -> None:
        cursor = self._con.execute(
            "UPDATE usuarios SET esmeraldas = esmeraldas - ? "
            "WHERE com_id = ? AND user_id = ? AND esmeraldas >= ?",
            (cantidad, str(com_id), user_id, cantidad),
        )
        if cursor.rowcount != 1:
            raise _VentaImposible

    def _poner_materiales(self, com_id, user_id: str, cosas: dict[str, int]) -> None:
        self._con.executemany(
            "INSERT INTO inventario (com_id, user_id, material, cantidad) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (com_id, user_id, material) DO UPDATE SET "
            "cantidad = inventario.cantidad + excluded.cantidad",
            [(str(com_id), user_id, m, c) for m, c in cosas.items()],
        )

    def _todo_o_nada(self, operacion) -> bool:
        """Hace la operación entera, o nada si falta algo por el camino."""
        try:
            with self._con:
                operacion()
        except _VentaImposible:
            return False
        return True

    def herramientas(self, com_id, user_id: str) -> set[str]:
        filas = self._con.execute(
            "SELECT herramienta FROM herramientas WHERE com_id = ? AND user_id = ?",
            (str(com_id), user_id),
        ).fetchall()
        return {f["herramienta"] for f in filas}

    def craftear(self, com_id, user_id: str, gasto: dict[str, int], da: dict[str, int] | None,
                 herramienta: str | None) -> bool:
        """Gasta los materiales y da lo crafteado. False si le falta algo."""

        def operacion():
            for material, cantidad in gasto.items():
                self._quitar_material(com_id, user_id, material, cantidad)
            if da:
                self._poner_materiales(com_id, user_id, da)
            if herramienta:
                self._con.execute(
                    "INSERT OR IGNORE INTO herramientas (com_id, user_id, herramienta) VALUES (?, ?, ?)",
                    (str(com_id), user_id, herramienta),
                )

        return self._todo_o_nada(operacion)

    def cobrar_esmeraldas(self, com_id, user_id: str, cantidad: int) -> bool:
        """Quita esmeraldas (por ejemplo, una apuesta). False si no tiene tantas."""
        return self._todo_o_nada(lambda: self._quitar_esmeraldas(com_id, user_id, cantidad))

    def pagar_esmeraldas(self, com_id, user_id: str, nickname: str | None, cantidad: int) -> None:
        """Da esmeraldas (por ejemplo, el premio de una apuesta)."""
        with self._con:
            self._sumar_esmeraldas(com_id, user_id, nickname, cantidad)

    def dar_esmeraldas(self, com_id, de_id: str, para_id: str, para_nick: str | None,
                       cantidad: int) -> bool:
        def operacion():
            self._quitar_esmeraldas(com_id, de_id, cantidad)
            self._sumar_esmeraldas(com_id, para_id, para_nick, cantidad)

        return self._todo_o_nada(operacion)

    def dar_material(self, com_id, de_id: str, para_id: str, material: str, cantidad: int) -> bool:
        def operacion():
            self._quitar_material(com_id, de_id, material, cantidad)
            self._poner_materiales(com_id, para_id, {material: cantidad})

        return self._todo_o_nada(operacion)

    #tienda

    def compras(self, com_id, user_id: str) -> set[str]:
        filas = self._con.execute(
            "SELECT articulo FROM compras WHERE com_id = ? AND user_id = ?", (str(com_id), user_id)
        ).fetchall()
        return {f["articulo"] for f in filas}

    def comprar(self, com_id, user_id: str, articulo: str, precio: int) -> bool:
        """False si no le llegan las esmeraldas."""

        def operacion():
            self._quitar_esmeraldas(com_id, user_id, precio)
            self._con.execute(
                "INSERT INTO compras (com_id, user_id, articulo) VALUES (?, ?, ?)",
                (str(com_id), user_id, articulo),
            )

        return self._todo_o_nada(operacion)

    def poner(self, com_id, user_id: str, columna: str, valor: str | None) -> None:
        """Pone (o quita, con None) el título o la mascota que se ve en el perfil."""
        #la columna no puede venir de fuera: solo estas
        if columna not in ("titulo", "mascota"):
            raise ValueError(f"columna no válida: {columna}")
        with self._con:
            self._con.execute(
                f"UPDATE usuarios SET {columna} = ? WHERE com_id = ? AND user_id = ?",
                (valor, str(com_id), user_id),
            )

    #mercado entre miembros

    def crear_oferta(self, com_id, user_id: str, nick: str | None, material: str, cantidad: int,
                     precio: int) -> Oferta | None:
        """Aparta los materiales del vendedor y los pone a la venta. None si no los tiene."""
        creada: list[int] = []

        def operacion():
            self._quitar_material(com_id, user_id, material, cantidad)
            cursor = self._con.execute(
                "INSERT INTO ofertas (com_id, vendedor_id, vendedor_nick, material, cantidad, precio, "
                "creada) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (str(com_id), user_id, nick, material, cantidad, precio, int(self._reloj())),
            )
            creada.append(cursor.lastrowid)

        if not self._todo_o_nada(operacion):
            return None
        return self.oferta(com_id, creada[0])

    def oferta(self, com_id, oferta_id: int) -> Oferta | None:
        fila = self._con.execute(
            "SELECT * FROM ofertas WHERE com_id = ? AND id = ?", (str(com_id), oferta_id)
        ).fetchone()
        return Oferta(**dict(fila)) if fila else None

    def ofertas(self, com_id) -> list[Oferta]:
        filas = self._con.execute(
            "SELECT * FROM ofertas WHERE com_id = ? ORDER BY id", (str(com_id),)
        ).fetchall()
        return [Oferta(**dict(f)) for f in filas]

    def comprar_oferta(self, com_id, oferta_id: int, comprador_id: str) -> bool:
        """Paga al vendedor y da los materiales al comprador. False si no le llega o ya no está."""
        oferta = self.oferta(com_id, oferta_id)
        if oferta is None:
            return False

        def operacion():
            cursor = self._con.execute("DELETE FROM ofertas WHERE id = ?", (oferta_id,))
            if cursor.rowcount != 1:
                raise _VentaImposible
            self._quitar_esmeraldas(com_id, comprador_id, oferta.precio)
            self._sumar_esmeraldas(com_id, oferta.vendedor_id, oferta.vendedor_nick, oferta.precio)
            self._poner_materiales(com_id, comprador_id, {oferta.material: oferta.cantidad})

        return self._todo_o_nada(operacion)

    def quitar_oferta(self, com_id, oferta_id: int, user_id: str) -> Oferta | None:
        """El vendedor la retira y recupera sus materiales."""
        oferta = self.oferta(com_id, oferta_id)
        if oferta is None or oferta.vendedor_id != user_id:
            return None
        with self._con:
            self._con.execute("DELETE FROM ofertas WHERE id = ?", (oferta_id,))
            self._poner_materiales(com_id, user_id, {oferta.material: oferta.cantidad})
        return oferta

    #misiones del día

    def avanzar_mision(self, com_id, user_id: str, nick: str | None, dia: str, clave: str,
                       cantidad: int, meta: int, premio: int) -> bool:
        """Suma progreso a una misión. True si con esto se completa (y se paga el premio)."""
        with self._con:
            self._con.execute(
                "INSERT INTO misiones (com_id, user_id, dia, clave, progreso) VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT (com_id, user_id, dia, clave) DO UPDATE SET "
                "progreso = misiones.progreso + excluded.progreso",
                (str(com_id), user_id, dia, clave, cantidad),
            )
            cursor = self._con.execute(
                "UPDATE misiones SET cobrada = 1 WHERE com_id = ? AND user_id = ? AND dia = ? "
                "AND clave = ? AND cobrada = 0 AND progreso >= ?",
                (str(com_id), user_id, dia, clave, meta),
            )
            if cursor.rowcount != 1:
                return False
            self._sumar_esmeraldas(com_id, user_id, nick, premio)
        return True

    def progreso_misiones(self, com_id, user_id: str, dia: str) -> dict[str, tuple[int, bool]]:
        filas = self._con.execute(
            "SELECT clave, progreso, cobrada FROM misiones WHERE com_id = ? AND user_id = ? AND dia = ?",
            (str(com_id), user_id, dia),
        ).fetchall()
        return {f["clave"]: (f["progreso"], bool(f["cobrada"])) for f in filas}

    def espera(self, com_id, user_id: str, accion: str) -> int:
        """Hasta cuándo tiene que esperar para volver a hacer esa acción (0 si puede ya)."""
        fila = self._con.execute(
            "SELECT hasta FROM esperas WHERE com_id = ? AND user_id = ? AND accion = ?",
            (str(com_id), user_id, accion),
        ).fetchone()
        return fila["hasta"] if fila else 0

    def poner_espera(self, com_id, user_id: str, accion: str, hasta: int) -> None:
        with self._con:
            self._con.execute(
                "INSERT INTO esperas (com_id, user_id, accion, hasta) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (com_id, user_id, accion) DO UPDATE SET hasta = excluded.hasta",
                (str(com_id), user_id, accion, hasta),
            )

    def cobrar_diario(self, com_id, user_id: str, nickname: str | None, hoy: str, ayer: str,
                      cuanto) -> tuple[int, int] | None:
        """Cobra el !diario. Devuelve (racha, esmeraldas), o None si ya lo cobró hoy.

        cuanto(racha) dice cuántas esmeraldas da esa racha.
        """
        with self._con:
            fila = self._con.execute(
                "SELECT ultimo, racha FROM diario WHERE com_id = ? AND user_id = ?",
                (str(com_id), user_id),
            ).fetchone()
            if fila and fila["ultimo"] == hoy:
                return None
            racha = fila["racha"] + 1 if fila and fila["ultimo"] == ayer else 1
            self._con.execute(
                "INSERT INTO diario (com_id, user_id, ultimo, racha) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (com_id, user_id) DO UPDATE SET ultimo = excluded.ultimo, "
                "racha = excluded.racha",
                (str(com_id), user_id, hoy, racha),
            )
            esmeraldas = cuanto(racha)
            self._sumar_esmeraldas(com_id, user_id, nickname, esmeraldas)
        return racha, esmeraldas
