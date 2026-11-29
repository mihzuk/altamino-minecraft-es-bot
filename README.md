# altamino-minecraft-es-bot

Bot para la comunidad de Minecraft en español de AltAmino, hecho con
[altamino.py](https://github.com/altamino/altamino.py).

Es un bot de la comunidad, no un proyecto oficial de AltAmino.

## Comandos

| Comando | Respuesta |
|---|---|
| `!ayuda` | Lista de comandos |
| `!reglas` | Reglas de la comunidad |
| `!consejo` | Un consejo aleatorio de Minecraft |
| `!dado` | Un número del 1 al 6 |
| `!creeper` | Una sorpresa |

También da la bienvenida a quien entra a un chat.

## Requisitos

- Python 3.10 o superior
- Una cuenta de AltAmino para el bot, unida a la comunidad y a los chats donde debe responder

## Instalación

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Configuración

Copia `.env.example` como `.env` y rellena el correo y la contraseña de la cuenta del bot.
La primera vez que arranque, el bot mostrará un Device ID: guárdalo en `.env` como `BOT_DEVICE_ID`.

## Uso

```bash
python main.py
```

## Pruebas

```bash
python -m unittest
```

Las pruebas simulan mensajes del servidor, así que no necesitan conexión ni credenciales.

## Estructura

```
main.py            Arranque del bot
bot/config.py      Lectura de la configuración (.env)
bot/textos.py      Textos que envía el bot
bot/comandos.py    Lógica de los comandos
bot/eventos.py     Manejadores de eventos del websocket
tests/             Pruebas sin conexión
```

Para añadir un comando, agrega su texto en `bot/textos.py` y una entrada en `COMANDOS` de `bot/comandos.py`.
