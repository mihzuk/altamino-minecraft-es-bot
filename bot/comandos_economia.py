"""Comandos de la economía: esmeraldas, materiales, herramientas, tienda, mercado y misiones.

Los números (precios, botín, recetas...) están en bot/economia.py.
"""

import random
import time
from datetime import date, timedelta

from bot import economia, textos
from bot.comandos import COMANDOS, Contexto, Respuesta, _miles, _nick_de, comando
from bot.tiempo import escribir_duracion


def _hoy() -> str:
    return date.today().isoformat()


def _mision(ctx: Contexto, clave: str, cantidad: int) -> str:
    """Suma a la misión del día, si la tiene. Devuelve una línea si con esto la completa."""
    for mision, texto, meta, premio in economia.misiones_del_dia(ctx.autor_id, _hoy()):
        if mision == clave and ctx.db.avanzar_mision(ctx.com_id, ctx.autor_id, ctx.autor_nick, _hoy(),
                                                     clave, cantidad, meta, premio):
            return "\n" + textos.MISION_COMPLETA.format(mision=texto.format(meta=meta), premio=premio)
    return ""


def _separar_cantidad(palabras: list[str]) -> tuple[list[str], list[int]]:
    """Separa los números del resto: ["diamante", "3", "100"] -> (["diamante"], [3, 100])."""
    numeros = [int(p) for p in palabras if p.isdigit()]
    return [p for p in palabras if not p.isdigit()], numeros


def _material_al_final(palabras: list[str]) -> str | None:
    """El material escrito al final, aunque delante haya un nick: "@Steve pez globo" -> pez_globo."""
    for inicio in range(len(palabras)):
        material = economia.leer_material(" ".join(palabras[inicio:]))
        if material is not None:
            return material
    return None


@comando("diario")
def _diario(ctx: Contexto) -> str:
    hoy = date.today()
    cobrado = ctx.db.cobrar_diario(ctx.com_id, ctx.autor_id, ctx.autor_nick, hoy.isoformat(),
                                   (hoy - timedelta(days=1)).isoformat(), economia.esmeraldas_diario)
    if cobrado is None:
        return textos.DIARIO_YA
    racha, esmeraldas = cobrado
    return textos.diario(esmeraldas, racha, ctx.db.esmeraldas(ctx.com_id, ctx.autor_id))


def _registrar_accion(nombre: str) -> None:
    """!minar, !pescar y !talar: consiguen materiales y luego hay que esperar un rato."""
    accion = economia.ACCIONES[nombre]

    def hacer(ctx: Contexto) -> str:
        ahora = int(time.time())
        hasta = ctx.db.espera(ctx.com_id, ctx.autor_id, nombre)
        if hasta > ahora:
            return textos.ESPERA_ACCION.format(accion=nombre, cuando=escribir_duracion(hasta - ahora))
        herramienta = economia.mejor_herramienta(nombre, ctx.db.herramientas(ctx.com_id, ctx.autor_id))
        cosas = economia.botin(nombre, herramienta=herramienta)
        ctx.db.guardar_materiales(ctx.com_id, ctx.autor_id, cosas)
        ctx.db.poner_espera(ctx.com_id, ctx.autor_id, nombre, ahora + accion.espera)
        frase = random.choice(accion.frases).format(nombre=textos.nombre(ctx.autor_nick),
                                                    cosas=economia.describir(cosas))
        con = economia.HERRAMIENTAS[herramienta].nombre if herramienta else None
        return textos.accion_economia(frase, escribir_duracion(accion.espera), con) + _mision(ctx, nombre, 1)

    comando(nombre)(hacer)


for _accion in economia.ACCIONES:
    _registrar_accion(_accion)


@comando("inventario")
async def _inventario(ctx: Contexto) -> str:
    user_id = ctx.menciones[0] if ctx.menciones else ctx.autor_id
    nombre = textos.nombre(ctx.autor_nick if user_id == ctx.autor_id else await _nick_de(ctx, user_id))
    cosas = ctx.db.inventario(ctx.com_id, user_id)
    esmeraldas = ctx.db.esmeraldas(ctx.com_id, user_id)
    filas = []
    for material, cantidad in cosas.items():
        if material not in economia.MATERIALES:
            continue
        precio = economia.MATERIALES[material].precio
        valor = f"{cantidad} (vale {cantidad * precio})" if precio else str(cantidad)
        filas.append((economia.MATERIALES[material].nombre, valor))
    herramientas = [economia.HERRAMIENTAS[h].nombre for h in economia.HERRAMIENTAS
                    if h in ctx.db.herramientas(ctx.com_id, user_id)]
    return textos.inventario(nombre, _miles(esmeraldas), filas, herramientas)


COMANDOS["bolsa"] = COMANDOS["inventario"]


@comando("esmeraldas")
async def _esmeraldas(ctx: Contexto) -> str:
    if ctx.menciones and ctx.menciones[0] != ctx.autor_id:
        nombre = textos.nombre(await _nick_de(ctx, ctx.menciones[0]))
        return textos.ESMERALDAS_DE.format(nombre=nombre,
                                           cantidad=_miles(ctx.db.esmeraldas(ctx.com_id, ctx.menciones[0])))
    return textos.ESMERALDAS_TUYAS.format(cantidad=_miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))


@comando("vender")
def _vender(ctx: Contexto) -> str:
    if not ctx.args:
        return textos.VENDER_FORMATO
    cosas = ctx.db.inventario(ctx.com_id, ctx.autor_id)
    #!vender todo (lo que no tiene precio, como los palos, no se vende)
    if ctx.args[0].lower() == "todo":
        ventas = {m: (c, economia.MATERIALES[m].precio) for m, c in cosas.items()
                  if m in economia.MATERIALES and economia.MATERIALES[m].precio > 0}
        if not ventas:
            return textos.VENDER_NADA
    else:
        #!vender diamante 2, !vender pez globo todo, !vender carbón (todos los que tengas)
        palabras = list(ctx.args)
        cantidad = None
        if len(palabras) > 1 and (palabras[-1].isdigit() or palabras[-1].lower() == "todo"):
            ultima = palabras.pop()
            cantidad = int(ultima) if ultima.isdigit() else None
        material = economia.leer_material(" ".join(palabras))
        if material is None:
            return textos.VENDER_FORMATO
        if economia.MATERIALES[material].precio <= 0:
            return textos.VENDER_SIN_PRECIO.format(material=economia.MATERIALES[material].nombre)
        tengo = cosas.get(material, 0)
        cantidad = tengo if cantidad is None else cantidad
        if cantidad <= 0 or tengo < cantidad:
            return textos.VENDER_NO_TIENES.format(material=economia.MATERIALES[material].nombre, tienes=tengo)
        ventas = {material: (cantidad, economia.MATERIALES[material].precio)}
    ganado = ctx.db.vender(ctx.com_id, ctx.autor_id, ctx.autor_nick, ventas)
    if ganado is None:
        return textos.VENDER_NADA
    vendido = economia.describir({m: c for m, (c, _) in ventas.items()})
    return textos.VENDER_OK.format(cosas=vendido, ganado=_miles(ganado),
                                   total=_miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id))) \
        + _mision(ctx, "vender", ganado)


#craftear
def _buscar_receta(texto: str) -> str | None:
    if economia.leer_material(texto) == "palo":
        return "palo"
    return economia.buscar(economia.HERRAMIENTAS, texto)


def _nombre_receta(clave: str) -> str:
    if clave in economia.HERRAMIENTAS:
        return economia.HERRAMIENTAS[clave].nombre
    return "4 Palos"


def _ingredientes(receta: economia.Receta) -> str:
    partes = []
    for material, cantidad in receta.ingredientes.items():
        nombre = "Tronco (cualquiera)" if material == "tronco" else economia.MATERIALES[material].nombre
        partes.append(f"{cantidad} {nombre}")
    return " + ".join(partes)


@comando("recetas")
def _recetas(ctx: Contexto) -> str:
    tiene = ctx.db.herramientas(ctx.com_id, ctx.autor_id)
    filas = []
    for clave, receta in economia.RECETAS.items():
        nombre = _nombre_receta(clave)
        if receta.herramienta in tiene:
            nombre += " (ya la tienes)"
        filas.append((nombre, _ingredientes(receta)))
    return textos.recetas(filas)


@comando("craftear")
def _craftear(ctx: Contexto) -> str:
    clave = _buscar_receta(" ".join(ctx.args)) if ctx.args else None
    if clave is None:
        return textos.CRAFTEAR_FORMATO
    receta = economia.RECETAS[clave]
    if receta.herramienta and receta.herramienta in ctx.db.herramientas(ctx.com_id, ctx.autor_id):
        return textos.CRAFTEAR_YA_LA_TIENES.format(herramienta=_nombre_receta(clave))
    gasto = economia.ingredientes_reales(receta, ctx.db.inventario(ctx.com_id, ctx.autor_id))
    if gasto is None or not ctx.db.craftear(ctx.com_id, ctx.autor_id, gasto, receta.da, receta.herramienta):
        return textos.CRAFTEAR_FALTA.format(cosa=_nombre_receta(clave), necesitas=_ingredientes(receta))
    if receta.herramienta:
        mejora = economia.HERRAMIENTAS[receta.herramienta]
        texto = textos.CRAFTEAR_HERRAMIENTA.format(herramienta=mejora.nombre, accion=mejora.accion)
    else:
        texto = textos.CRAFTEAR_OK.format(cosa=economia.describir(receta.da),
                                          gasto=economia.describir(gasto))
    return texto + _mision(ctx, "craftear", 1)


#dar esmeraldas o materiales a otro
@comando("dar")
async def _dar(ctx: Contexto) -> str:
    if not ctx.menciones:
        return textos.DAR_FORMATO
    para = ctx.menciones[0]
    if para == ctx.autor_id or para == ctx.bot_id:
        return textos.DAR_A_TI_MISMO if para == ctx.autor_id else textos.DAR_A_BIGOTES
    palabras, numeros = _separar_cantidad(ctx.args)
    if not numeros or numeros[-1] <= 0:
        return textos.DAR_FORMATO
    cantidad = numeros[-1]
    material = _material_al_final([p for p in palabras if not p.startswith("@")])
    nick = await _nick_de(ctx, para)
    nombre = textos.nombre(nick)
    if material is None:
        if not ctx.db.dar_esmeraldas(ctx.com_id, ctx.autor_id, para, nick, cantidad):
            return textos.DAR_NO_TIENES.format(cosa="esmeraldas")
        cosa = f"{_miles(cantidad)} esmeraldas"
    else:
        if not ctx.db.dar_material(ctx.com_id, ctx.autor_id, para, material, cantidad):
            return textos.DAR_NO_TIENES.format(cosa=economia.MATERIALES[material].nombre)
        cosa = economia.describir({material: cantidad})
    return Respuesta(textos.DAR_OK.format(de=textos.nombre(ctx.autor_nick), para=textos.mencion(nombre),
                                          cosa=cosa),
                     menciones=[para])


#tienda
@comando("tienda")
def _tienda(ctx: Contexto) -> str:
    compradas = ctx.db.compras(ctx.com_id, ctx.autor_id)

    def filas(tipo):
        return [(clave, a.nombre, _miles(a.precio), clave in compradas)
                for clave, a in economia.TIENDA.items() if a.tipo == tipo]

    return textos.tienda(filas("titulo"), filas("mascota"),
                         _miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))


@comando("comprar")
def _comprar(ctx: Contexto) -> str:
    clave = economia.buscar(economia.TIENDA, " ".join(ctx.args)) if ctx.args else None
    if clave is None:
        return textos.COMPRAR_FORMATO
    articulo = economia.TIENDA[clave]
    if clave in ctx.db.compras(ctx.com_id, ctx.autor_id):
        return textos.COMPRAR_YA.format(nombre=articulo.nombre)
    if not ctx.db.comprar(ctx.com_id, ctx.autor_id, clave, articulo.precio):
        return textos.COMPRAR_POBRE.format(nombre=articulo.nombre, precio=_miles(articulo.precio),
                                           tienes=_miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))
    #lo recién comprado se pone directamente
    ctx.db.poner(ctx.com_id, ctx.autor_id, articulo.tipo, clave)
    plantilla = textos.COMPRAR_TITULO if articulo.tipo == "titulo" else textos.COMPRAR_MASCOTA
    return plantilla.format(nombre=articulo.nombre)


def _cambiar_puesto(ctx: Contexto, tipo: str) -> str | None:
    """!titulo leyenda o !mascota lobo: cambia a otro de los que ya tiene. None si no se pidió."""
    if not ctx.args:
        return None
    if ctx.args[0].lower() == "quitar":
        ctx.db.poner(ctx.com_id, ctx.autor_id, tipo, None)
        return textos.QUITADO
    clave = economia.buscar(economia.TIENDA, " ".join(ctx.args))
    if clave is None or economia.TIENDA[clave].tipo != tipo or clave not in ctx.db.compras(ctx.com_id, ctx.autor_id):
        return textos.NO_LO_TIENES
    ctx.db.poner(ctx.com_id, ctx.autor_id, tipo, clave)
    return textos.PUESTO.format(nombre=economia.TIENDA[clave].nombre)


@comando("titulo")
def _titulo(ctx: Contexto) -> str:
    cambio = _cambiar_puesto(ctx, "titulo")
    if cambio is not None:
        return cambio
    suyos = [economia.TIENDA[c].nombre for c in economia.TIENDA
             if c in ctx.db.compras(ctx.com_id, ctx.autor_id) and economia.TIENDA[c].tipo == "titulo"]
    return textos.mis_titulos(suyos)


@comando("mascota")
def _mascota(ctx: Contexto) -> str:
    cambio = _cambiar_puesto(ctx, "mascota")
    if cambio is not None:
        return cambio
    usuario = ctx.db.usuario(ctx.com_id, ctx.autor_id)
    clave = usuario.mascota if usuario else None
    if clave not in economia.TIENDA:
        return textos.SIN_MASCOTA
    frase = random.choice(economia.ACCIONES_MASCOTA)
    return textos.roleplay(frase.format(mascota="El " + economia.TIENDA[clave].nombre.lower(),
                                        nombre=textos.nombre(ctx.autor_nick)))


#mercado entre miembros
@comando("mercado")
def _mercado(ctx: Contexto):
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion == "vender":
        palabras, numeros = _separar_cantidad(ctx.args[1:])
        material = economia.leer_material(" ".join(palabras)) if palabras else None
        if material is None or len(numeros) != 2 or min(numeros) <= 0:
            return textos.MERCADO_FORMATO
        cantidad, precio = numeros
        if precio > economia.MAX_PRECIO:
            return textos.MERCADO_CARO.format(maximo=_miles(economia.MAX_PRECIO))
        mias = [o for o in ctx.db.ofertas(ctx.com_id) if o.vendedor_id == ctx.autor_id]
        if len(mias) >= economia.MAX_OFERTAS:
            return textos.MERCADO_LIMITE.format(maximo=economia.MAX_OFERTAS)
        oferta = ctx.db.crear_oferta(ctx.com_id, ctx.autor_id, ctx.autor_nick, material, cantidad, precio)
        if oferta is None:
            return textos.DAR_NO_TIENES.format(cosa=economia.MATERIALES[material].nombre)
        return textos.MERCADO_PUESTA.format(numero=oferta.id, cosa=economia.describir({material: cantidad}),
                                            precio=_miles(precio))
    if opcion in ("comprar", "quitar"):
        if len(ctx.args) < 2 or not ctx.args[1].isdigit():
            return textos.MERCADO_FORMATO
        numero = int(ctx.args[1])
        oferta = ctx.db.oferta(ctx.com_id, numero)
        if oferta is None:
            return textos.MERCADO_NO_EXISTE
        cosa = economia.describir({oferta.material: oferta.cantidad})
        if opcion == "quitar":
            if ctx.db.quitar_oferta(ctx.com_id, numero, ctx.autor_id) is None:
                return textos.MERCADO_NO_ES_TUYA
            return textos.MERCADO_QUITADA.format(cosa=cosa)
        if oferta.vendedor_id == ctx.autor_id:
            return textos.MERCADO_PROPIA
        if not ctx.db.comprar_oferta(ctx.com_id, numero, ctx.autor_id):
            return textos.COMPRAR_POBRE.format(nombre=cosa, precio=_miles(oferta.precio),
                                               tienes=_miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))
        return Respuesta(textos.MERCADO_VENDIDA.format(
            comprador=textos.nombre(ctx.autor_nick),
            vendedor=textos.mencion(textos.nombre(oferta.vendedor_nick)),
            cosa=cosa, precio=_miles(oferta.precio)), menciones=[oferta.vendedor_id])
    filas = [(f"#{o.id}", f"{economia.describir({o.material: o.cantidad})} por {_miles(o.precio)} "
                          f"esmeraldas ({textos.nombre(o.vendedor_nick)})")
             for o in ctx.db.ofertas(ctx.com_id)[:15]]
    return textos.mercado(filas)


#misiones del día
@comando("misiones")
def _misiones(ctx: Contexto) -> str:
    progreso = ctx.db.progreso_misiones(ctx.com_id, ctx.autor_id, _hoy())
    filas = []
    for clave, texto, meta, premio in economia.misiones_del_dia(ctx.autor_id, _hoy()):
        hecho, cobrada = progreso.get(clave, (0, False))
        estado = "hecha ✓" if cobrada else f"{min(hecho, meta)}/{meta} · {premio} esmeraldas"
        filas.append((texto.format(meta=meta), estado))
    return textos.misiones(filas)
