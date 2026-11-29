"""Punto de entrada: inicia sesión y mantiene el bot conectado."""

import asyncio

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
    config = Config.desde_entorno()
    if not config.email or not config.password:
        raise SystemExit("Falta BOT_EMAIL o BOT_PASSWORD en el archivo .env")

    client = crear_cliente(config)
    await client.login(config.email, config.password)
    print(f"Bot conectado. Device ID: {client.deviceId}")
    if not config.device_id:
        print("Guarda ese Device ID en .env como BOT_DEVICE_ID para usar siempre el mismo.")
    await client.socket_wait()


if __name__ == "__main__":
    asyncio.run(main())
