"""Punto de entrada: inicia sesión y mantiene el bot conectado."""

import asyncio
import logging

import altamino
from altamino.utils import exceptions

from bot import eventos
from bot.config import Config
from bot.db import BaseDeDatos

#errores de inicio de sesión con un mensaje claro en vez del error largo en inglés
ERRORES_LOGIN = {
    exceptions.InvalidAccountOrPassword: "Correo o contraseña incorrectos. Revisa BOT_EMAIL y BOT_PASSWORD en .env",
    exceptions.InvalidEmail: "El correo de BOT_EMAIL no es válido. Revísalo en .env",
    exceptions.InvalidPassword: "La contraseña de BOT_PASSWORD no es válida. Revísala en .env",
    exceptions.AccountDoesntExist: "No existe ninguna cuenta con el correo de BOT_EMAIL",
    exceptions.TooManyRequests: "Demasiados intentos seguidos. Espera unos minutos y vuelve a probar",
}


def crear_cliente(config: Config, db: BaseDeDatos) -> altamino.AsyncClient:
    client = altamino.AsyncClient(
        deviceId=config.device_id,
        community_language="es",
        accept_language="es-es",
    )
    eventos.registrar(client, config, db)
    return client


async def iniciar_sesion(client, config: Config) -> None:
    try:
        await client.login(config.email, config.password)
    except tuple(ERRORES_LOGIN) as error:
        mensaje = next(m for tipo, m in ERRORES_LOGIN.items() if isinstance(error, tipo))
        raise SystemExit(mensaje) from None


async def main() -> None:
    #así se ven en consola los errores del bot y los avisos de reconexión de altamino
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    config = Config.desde_entorno()
    if not config.email or not config.password:
        raise SystemExit("Falta BOT_EMAIL o BOT_PASSWORD en el archivo .env")

    db = BaseDeDatos(config.ruta_db)
    client = crear_cliente(config, db)
    try:
        await iniciar_sesion(client, config)
        print(f"Bot conectado. Device ID: {client.deviceId}")
        if not config.device_id:
            print("Guarda ese Device ID en .env como BOT_DEVICE_ID para usar siempre el mismo.")
        #si se cae la conexión, altamino vuelve a conectar solo, no hace falta un bucle aquí
        await client.socket_wait()
    finally:
        db.cerrar()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot apagado.")
