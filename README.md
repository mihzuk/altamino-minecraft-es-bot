# altamino-minecraft-es-bot

[![Pruebas](https://github.com/mihzuk/altamino-minecraft-es-bot/actions/workflows/pruebas.yml/badge.svg)](https://github.com/mihzuk/altamino-minecraft-es-bot/actions/workflows/pruebas.yml)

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

También da la bienvenida a quien entra a un chat (una vez cada 5 minutos por persona, por si entra y sale).

Anti-spam: cada usuario tiene que esperar 3 segundos entre comandos en el mismo chat.
Se cambia con `BOT_ESPERA_SEGUNDOS` en `.env`.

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
pip install -r requirements-dev.txt
python -m unittest
ruff check .
```

GitHub Actions ejecuta lo mismo en cada push y en cada pull request,
con Python 3.10 y 3.13 en Linux y con Python 3.13 en Windows.

Las pruebas simulan mensajes del servidor, así que no necesitan conexión ni credenciales.
`tests/test_comandos.py` funciona incluso sin altamino instalado.

## Estructura

```
main.py            Arranque del bot
bot/config.py      Lectura de la configuración (.env)
bot/textos.py      Textos que envía el bot y el prefijo de los comandos
bot/comandos.py    Lógica de los comandos
bot/eventos.py     Manejadores de eventos del websocket
bot/antispam.py    Límite de tiempo entre comandos
tests/             Pruebas sin conexión
.github/           Pruebas automáticas, plantillas de issues y pull requests
```

Para añadir un comando, agrega su texto en `bot/textos.py` y una entrada en `COMANDOS` de `bot/comandos.py`.

## Contribuir

Lee [CONTRIBUTING.md](CONTRIBUTING.md). Para problemas de seguridad, mira [SECURITY.md](SECURITY.md).

## Licencia

[MIT](LICENSE)
