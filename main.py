"""Punto de entrada: inicia sesión y mantiene el bot conectado."""

import asyncio
import logging

import altamino

from bot import eventos
from bot.config import Config


def crear_cliente(config: Config) -> altamino.AsyncClient:
    client = altamino.AsyncClient(
        deviceId=config.device_id,
        community_language="es",
        accept_language="es-es",
    )
    eventos.registrar(client, config)
    return client


async def main() -> None:
    #así se ven en consola los errores del bot y los avisos de reconexión de altamino
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    config = Config.desde_entorno()
    if not config.email or not config.password:
        raise SystemExit("Falta BOT_EMAIL o BOT_PASSWORD en el archivo .env")

    client = crear_cliente(config)
    await client.login(config.email, config.password)
    print(f"Bot conectado. Device ID: {client.deviceId}")
    if not config.device_id:
        print("Guarda ese Device ID en .env como BOT_DEVICE_ID para usar siempre el mismo.")
    #si se cae la conexión, altamino vuelve a conectar solo, no hace falta un bucle aquí
    await client.socket_wait()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot apagado.")
