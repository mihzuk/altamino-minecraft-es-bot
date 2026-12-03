"""Comandos de la economía: esmeraldas, materiales, herramientas, tienda, mercado y misiones.

Los números (precios, botín, recetas...) están en bot/funciones/economia/reglas_economia.py.
"""

import random
import time
from datetime import timedelta

from bot import textos
from bot.comandos.base import COMANDOS, Contexto, Respuesta, comando, miles, nick_de
from bot.funciones.economia import regalos, reglas_economia
from bot.funciones.economia.reglas_economia import TIENDA
from bot.funciones.gatito import gatito
from bot.funciones.perfil import apariencia
from bot.funciones.perfil.comandos import cambiar_puesto
from bot.funciones.temporada import temporada
from bot.nucleo import tiempo
from bot.nucleo.tiempo import escribir_duracion


def _hoy() -> str:
    return tiempo.hoy().isoformat()


def _mision(ctx: Contexto, clave: str, cantidad: int) -> str:
    """Suma a la misión del día, si la tiene. Devuelve una línea si con esto la completa."""
    for mision, texto, meta, premio in reglas_economia.misiones_del_dia(ctx.autor_id, _hoy()):
        if mision == clave and ctx.db.avanzar_mision(ctx.com_id, ctx.autor_id, ctx.autor_nick, _hoy(),
                                                     clave, cantidad, meta, premio):
            temporada.sumar(ctx.db, ctx.com_id, ctx.autor_id, ctx.autor_nick, "mision")
            return "\n" + textos.MISION_COMPLETA.format(mision=texto.format(meta=meta), premio=premio)
    return ""


def _separar_cantidad(palabras: list[str]) -> tuple[list[str], list[int]]:
    """Separa los números del resto: ["diamante", "3", "100"] -> (["diamante"], [3, 100])."""
    numeros = [int(p) for p in palabras if p.isdigit()]
    return [p for p in palabras if not p.isdigit()], numeros


def _material_al_final(palabras: list[str]) -> str | None:
    """El material escrito al final, aunque delante haya un nick: "@Steve pez globo" -> pez_globo."""
    for inicio in range(len(palabras)):
        material = reglas_economia.leer_material(" ".join(palabras[inicio:]))
        if material is not None:
            return material
    return None


@comando("diario")
def _diario(ctx: Contexto) -> str:
    hoy = tiempo.hoy()
    cobrado = ctx.db.cobrar_diario(ctx.com_id, ctx.autor_id, ctx.autor_nick, hoy.isoformat(),
                                   (hoy - timedelta(days=1)).isoformat(), reglas_economia.esmeraldas_diario)
    if cobrado is None:
        return textos.DIARIO_YA
    racha, esmeraldas = cobrado
    #si Bigotes está feliz (bien cuidado por todos), el diario da un poco más
    bono = gatito.bono_diario(ctx.db, ctx.com_id, esmeraldas)
    if bono:
        ctx.db.pagar_esmeraldas(ctx.com_id, ctx.autor_id, ctx.autor_nick, bono)
    texto = textos.diario(esmeraldas, racha, ctx.db.esmeraldas(ctx.com_id, ctx.autor_id))
    if bono:
        texto += "\n" + textos.DIARIO_BONO.format(bono=bono)
    return texto


def _registrar_accion(nombre: str) -> None:
    """!minar, !pescar y !talar: consiguen materiales y luego hay que esperar un rato."""
    accion = reglas_economia.ACCIONES[nombre]

    def hacer(ctx: Contexto) -> str:
        ahora = int(time.time())
        hasta = ctx.db.espera(ctx.com_id, ctx.autor_id, nombre)
        if hasta > ahora:
            return textos.ESPERA_ACCION.format(accion=nombre, cuando=escribir_duracion(hasta - ahora))
        herramienta = reglas_economia.mejor_herramienta(nombre, ctx.db.herramientas(ctx.com_id, ctx.autor_id))
        cosas = reglas_economia.botin(nombre, herramienta=herramienta)
        ctx.db.guardar_materiales(ctx.com_id, ctx.autor_id, cosas)
        ctx.db.poner_espera(ctx.com_id, ctx.autor_id, nombre, ahora + accion.espera)
        frase = random.choice(accion.frases).format(nombre=textos.nombre(ctx.autor_nick),
                                                    cosas=reglas_economia.describir(cosas))
        con = reglas_economia.HERRAMIENTAS[herramienta].nombre if herramienta else None
        return textos.accion_economia(frase, escribir_duracion(accion.espera), con) + _mision(ctx, nombre, 1)

    comando(nombre, mundo="minecraft")(hacer)


for _accion in reglas_economia.ACCIONES:
    _registrar_accion(_accion)


@comando("inventario", persona=True, mundo="minecraft")
async def _inventario(ctx: Contexto) -> str:
    user_id = ctx.menciones[0] if ctx.menciones else ctx.autor_id
    nombre = textos.nombre(ctx.autor_nick if user_id == ctx.autor_id else await nick_de(ctx, user_id))
    cosas = ctx.db.inventario(ctx.com_id, user_id)
    esmeraldas = ctx.db.esmeraldas(ctx.com_id, user_id)
    filas = []
    for material, cantidad in cosas.items():
        if material not in reglas_economia.MATERIALES:
            continue
        precio = reglas_economia.MATERIALES[material].precio
        valor = f"{cantidad} (vale {cantidad * precio})" if precio else str(cantidad)
        filas.append((reglas_economia.MATERIALES[material].nombre, valor))
    herramientas = [reglas_economia.HERRAMIENTAS[h].nombre for h in reglas_economia.HERRAMIENTAS
                    if h in ctx.db.herramientas(ctx.com_id, user_id)]
    return textos.inventario(nombre, miles(esmeraldas), filas, herramientas)


COMANDOS["bolsa"] = COMANDOS["inventario"]


@comando("esmeraldas", persona=True)
async def _esmeraldas(ctx: Contexto) -> str:
    if ctx.menciones and ctx.menciones[0] != ctx.autor_id:
        nombre = textos.nombre(await nick_de(ctx, ctx.menciones[0]))
        return textos.ESMERALDAS_DE.format(nombre=nombre,
                                           cantidad=miles(ctx.db.esmeraldas(ctx.com_id, ctx.menciones[0])))
    return textos.ESMERALDAS_TUYAS.format(cantidad=miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))


@comando("vender", mundo="minecraft")
def _vender(ctx: Contexto) -> str:
    if not ctx.args:
        return textos.VENDER_FORMATO
    cosas = ctx.db.inventario(ctx.com_id, ctx.autor_id)
    #!vender todo (lo que no tiene precio, como los palos, no se vende)
    if ctx.args[0].lower() == "todo":
        ventas = {m: (c, reglas_economia.MATERIALES[m].precio) for m, c in cosas.items()
                  if m in reglas_economia.MATERIALES and reglas_economia.MATERIALES[m].precio > 0}
        if not ventas:
            return textos.VENDER_NADA
    else:
        #!vender diamante 2, !vender pez globo todo, !vender carbón (todos los que tengas)
        palabras = list(ctx.args)
        cantidad = None
        if len(palabras) > 1 and (palabras[-1].isdigit() or palabras[-1].lower() == "todo"):
            ultima = palabras.pop()
            cantidad = int(ultima) if ultima.isdigit() else None
        material = reglas_economia.leer_material(" ".join(palabras))
        if material is None:
            return textos.VENDER_FORMATO
        if reglas_economia.MATERIALES[material].precio <= 0:
            return textos.VENDER_SIN_PRECIO.format(material=reglas_economia.MATERIALES[material].nombre)
        tengo = cosas.get(material, 0)
        cantidad = tengo if cantidad is None else cantidad
        if cantidad <= 0 or tengo < cantidad:
            return textos.VENDER_NO_TIENES.format(material=reglas_economia.MATERIALES[material].nombre, tienes=tengo)
        ventas = {material: (cantidad, reglas_economia.MATERIALES[material].precio)}
    ganado = ctx.db.vender(ctx.com_id, ctx.autor_id, ctx.autor_nick, ventas)
    if ganado is None:
        return textos.VENDER_NADA
    vendido = reglas_economia.describir({m: c for m, (c, _) in ventas.items()})
    return textos.VENDER_OK.format(cosas=vendido, ganado=miles(ganado),
                                   total=miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id))) \
        + _mision(ctx, "vender", ganado)


#craftear
def _buscar_receta(texto: str) -> str | None:
    if reglas_economia.leer_material(texto) == "palo":
        return "palo"
    return reglas_economia.buscar(reglas_economia.HERRAMIENTAS, texto)


def _nombre_receta(clave: str) -> str:
    if clave in reglas_economia.HERRAMIENTAS:
        return reglas_economia.HERRAMIENTAS[clave].nombre
    return "4 Palos"


def _ingredientes(receta: reglas_economia.Receta) -> str:
    partes = []
    for material, cantidad in receta.ingredientes.items():
        nombre = "Tronco (cualquiera)" if material == "tronco" else reglas_economia.MATERIALES[material].nombre
        partes.append(f"{cantidad} {nombre}")
    return " + ".join(partes)


@comando("recetas", mundo="minecraft")
def _recetas(ctx: Contexto) -> str:
    tiene = ctx.db.herramientas(ctx.com_id, ctx.autor_id)
    filas = []
    for clave, receta in reglas_economia.RECETAS.items():
        nombre = _nombre_receta(clave)
        if receta.herramienta in tiene:
            nombre += " (ya la tienes)"
        filas.append((nombre, _ingredientes(receta)))
    return textos.recetas(filas)


@comando("craftear", mundo="minecraft")
def _craftear(ctx: Contexto) -> str:
    clave = _buscar_receta(" ".join(ctx.args)) if ctx.args else None
    if clave is None:
        return textos.CRAFTEAR_FORMATO
    receta = reglas_economia.RECETAS[clave]
    if receta.herramienta and receta.herramienta in ctx.db.herramientas(ctx.com_id, ctx.autor_id):
        return textos.CRAFTEAR_YA_LA_TIENES.format(herramienta=_nombre_receta(clave))
    gasto = reglas_economia.ingredientes_reales(receta, ctx.db.inventario(ctx.com_id, ctx.autor_id))
    if gasto is None or not ctx.db.craftear(ctx.com_id, ctx.autor_id, gasto, receta.da, receta.herramienta):
        return textos.CRAFTEAR_FALTA.format(cosa=_nombre_receta(clave), necesitas=_ingredientes(receta))
    if receta.herramienta:
        mejora = reglas_economia.HERRAMIENTAS[receta.herramienta]
        plantilla = textos.CRAFTEAR_ESCUDO if mejora.accion == "defender" else textos.CRAFTEAR_HERRAMIENTA
        texto = plantilla.format(herramienta=mejora.nombre, accion=mejora.accion)
    else:
        texto = textos.CRAFTEAR_OK.format(cosa=reglas_economia.describir(receta.da or {}),
                                          gasto=reglas_economia.describir(gasto))
    return texto + _mision(ctx, "craftear", 1)


#dar esmeraldas o materiales a otro
@comando("dar", persona=True)
async def _dar(ctx: Contexto) -> str | Respuesta:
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
    #primero, si lo tiene; luego, el límite diario (los materiales cuentan por lo que valen)
    if material is None and ctx.db.esmeraldas(ctx.com_id, ctx.autor_id) < cantidad:
        return textos.DAR_NO_TIENES.format(cosa="esmeraldas")
    if material is not None and ctx.db.inventario(ctx.com_id, ctx.autor_id).get(material, 0) < cantidad:
        return textos.DAR_NO_TIENES.format(cosa=reglas_economia.MATERIALES[material].nombre)
    valor = cantidad if material is None else reglas_economia.valor(material, cantidad)
    queda = regalos.queda(ctx.db, ctx.com_id, ctx.autor_id, _hoy())
    if valor > queda:
        return textos.DAR_LIMITE.format(maximo=miles(reglas_economia.MAX_REGALO_AL_DIA), queda=miles(queda))
    nick = await nick_de(ctx, para)
    nombre = textos.nombre(nick)
    if material is None:
        if not ctx.db.dar_esmeraldas(ctx.com_id, ctx.autor_id, para, nick, cantidad):
            return textos.DAR_NO_TIENES.format(cosa="esmeraldas")
        cosa = f"{miles(cantidad)} esmeraldas"
    else:
        if not ctx.db.dar_material(ctx.com_id, ctx.autor_id, para, material, cantidad):
            return textos.DAR_NO_TIENES.format(cosa=reglas_economia.MATERIALES[material].nombre)
        cosa = reglas_economia.describir({material: cantidad})
    regalos.apuntar(ctx.db, ctx.com_id, ctx.autor_id, _hoy(), valor)
    return Respuesta(textos.DAR_OK.format(de=textos.nombre(ctx.autor_nick), para=textos.mencion(nombre),
                                          cosa=cosa),
                     menciones=[para])


#tienda (lo que se compra se pone con los comandos de bot/funciones/perfil/comandos.py)
#!tienda: títulos y mascotas; !tienda fondos y !tienda marcos: lo de la tarjeta de perfil
_SECCIONES_TIENDA = {"fondos": "fondo", "fondo": "fondo", "marcos": "marco", "marco": "marco"}


@comando("tienda")
def _tienda(ctx: Contexto) -> str:
    compradas = ctx.db.compras(ctx.com_id, ctx.autor_id)

    def filas(tipo):
        #los exclusivos solo salen a quien ya los ha ganado; lo gratis no se vende
        return [(clave, a.nombre, miles(a.precio), clave in compradas)
                for clave, a in TIENDA.items()
                if a.tipo == tipo and not a.gratis and a.hay_en(ctx.tema)
                and (not a.exclusivo or clave in compradas)]

    tienes = miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id))
    seccion = _SECCIONES_TIENDA.get(ctx.args[0].lower()) if ctx.args else None
    if seccion is not None:
        return textos.tienda_tarjeta(seccion, filas(seccion), tienes)
    return textos.tienda(filas("titulo"), filas("mascota"), tienes)


@comando("comprar")
def _comprar(ctx: Contexto) -> str:
    clave = reglas_economia.buscar(TIENDA, " ".join(ctx.args), tema=ctx.tema) if ctx.args else None
    if clave is None or not TIENDA[clave].hay_en(ctx.tema):
        return textos.COMPRAR_FORMATO
    articulo = TIENDA[clave]
    if apariencia.tiene(ctx.db, ctx.com_id, ctx.autor_id, clave):
        return textos.COMPRAR_YA.format(nombre=articulo.nombre)
    if articulo.exclusivo:
        return textos.COMPRAR_EXCLUSIVO.format(nombre=articulo.nombre, como=articulo.se_gana)
    if not ctx.db.comprar(ctx.com_id, ctx.autor_id, clave, articulo.precio):
        return textos.COMPRAR_POBRE.format(nombre=articulo.nombre, precio=miles(articulo.precio),
                                           tienes=miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))
    #lo recién comprado se pone directamente
    apariencia.poner(ctx.db, ctx.com_id, ctx.autor_id, articulo.tipo, clave)
    return textos.COMPRADO[articulo.tipo].format(nombre=articulo.nombre)


@comando("mascota")
def _mascota(ctx: Contexto) -> str:
    cambio = cambiar_puesto(ctx, "mascota")
    if cambio is not None:
        return cambio
    clave = apariencia.de(ctx.db, ctx.com_id, ctx.autor_id).mascota
    if clave is None:
        return textos.SIN_MASCOTA
    frase = random.choice(reglas_economia.acciones_mascota(ctx.tema.carpeta))
    return textos.roleplay(frase.format(mascota="El " + TIENDA[clave].nombre.lower(),
                                        nombre=textos.nombre(ctx.autor_nick)))


#mercado entre miembros
@comando("mercado", mundo="minecraft")
def _mercado(ctx: Contexto):
    opcion = ctx.args[0].lower() if ctx.args else ""
    if opcion == "vender":
        palabras, numeros = _separar_cantidad(ctx.args[1:])
        material = reglas_economia.leer_material(" ".join(palabras)) if palabras else None
        if material is None or len(numeros) != 2 or min(numeros) <= 0:
            return textos.MERCADO_FORMATO
        cantidad, precio = numeros
        if precio > reglas_economia.MAX_PRECIO:
            return textos.MERCADO_CARO.format(maximo=miles(reglas_economia.MAX_PRECIO))
        mias = [o for o in ctx.db.ofertas(ctx.com_id) if o.vendedor_id == ctx.autor_id]
        if len(mias) >= reglas_economia.MAX_OFERTAS:
            return textos.MERCADO_LIMITE.format(maximo=reglas_economia.MAX_OFERTAS)
        oferta = ctx.db.crear_oferta(ctx.com_id, ctx.autor_id, ctx.autor_nick, material, cantidad, precio)
        if oferta is None:
            return textos.DAR_NO_TIENES.format(cosa=reglas_economia.MATERIALES[material].nombre)
        return textos.MERCADO_PUESTA.format(numero=oferta.id, cosa=reglas_economia.describir({material: cantidad}),
                                            precio=miles(precio))
    if opcion in ("comprar", "quitar"):
        if len(ctx.args) < 2 or not ctx.args[1].isdigit():
            return textos.MERCADO_FORMATO
        numero = int(ctx.args[1])
        oferta = ctx.db.oferta(ctx.com_id, numero)
        if oferta is None:
            return textos.MERCADO_NO_EXISTE
        cosa = reglas_economia.describir({oferta.material: oferta.cantidad})
        if opcion == "quitar":
            if ctx.db.quitar_oferta(ctx.com_id, numero, ctx.autor_id) is None:
                return textos.MERCADO_NO_ES_TUYA
            return textos.MERCADO_QUITADA.format(cosa=cosa)
        if oferta.vendedor_id == ctx.autor_id:
            return textos.MERCADO_PROPIA
        comision = reglas_economia.comision(oferta.precio)
        if not ctx.db.comprar_oferta(ctx.com_id, numero, ctx.autor_id, comision):
            return textos.COMPRAR_POBRE.format(nombre=cosa, precio=miles(oferta.precio),
                                               tienes=miles(ctx.db.esmeraldas(ctx.com_id, ctx.autor_id)))
        return Respuesta(textos.MERCADO_VENDIDA.format(
            comprador=textos.nombre(ctx.autor_nick),
            vendedor=textos.mencion(textos.nombre(oferta.vendedor_nick)),
            cosa=cosa, precio=miles(oferta.precio), recibe=miles(oferta.precio - comision),
            comision=miles(comision)), menciones=[oferta.vendedor_id])
    filas = [(f"#{o.id}", f"{reglas_economia.describir({o.material: o.cantidad})} por {miles(o.precio)} "
                          f"esmeraldas ({textos.nombre(o.vendedor_nick)})")
             for o in ctx.db.ofertas(ctx.com_id)[:15]]
    return textos.mercado(filas)


#misiones del día
@comando("misiones", mundo="minecraft")
def _misiones(ctx: Contexto) -> str:
    progreso = ctx.db.progreso_misiones(ctx.com_id, ctx.autor_id, _hoy())
    filas = []
    for clave, texto, meta, premio in reglas_economia.misiones_del_dia(ctx.autor_id, _hoy()):
        hecho, cobrada = progreso.get(clave, (0, False))
        estado = "hecha ✓" if cobrada else f"{min(hecho, meta)}/{meta} · {premio} esmeraldas"
        filas.append((texto.format(meta=meta), estado))
    return textos.misiones(filas)
