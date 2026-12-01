# Contribuir

¡Gracias por querer mejorar el bot!

## Preparar el entorno

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Hacer un cambio

1. Crea una rama desde `main`: `git switch -c mi-cambio`.
2. Haz el cambio. Para añadir un comando, pon su texto en el módulo de su área de `bot/textos/`,
   una función con `@comando("nombre")` en el módulo de su área dentro de `bot/comandos/`
   (comunidad, juegos, roleplay, actividades, economia o staff) y una línea en la ayuda.
   Si es solo para el staff, usa `@comando("nombre", solo_staff=True)` y ponlo en `SECCION_STAFF`.
   Las peticiones directas al servidor de AltAmino van en `bot/amino/api.py`, nunca sueltas.
3. Comprueba que todo pasa:
   ```bash
   python -m unittest
   ruff check .
   ```
4. Abre un pull request. GitHub Actions ejecuta las mismas pruebas solo.

Las pruebas simulan mensajes del servidor, así que no necesitan conexión ni credenciales.

## Estructura

```
main.py              Arranque del bot
bot/
├── nucleo/          Lo que usa todo el bot
│   ├── config.py    Lectura del .env (solo secretos y arranque)
│   ├── ajustes.py   Ajustes que el staff cambia con !config
│   ├── db/          Base de datos SQLite: conexión, migraciones y consultas por área
│   ├── tiempo.py    Hora de la comunidad, fechas y duraciones como 30m o 1h30m
│   ├── antispam.py  Límite de tiempo entre comandos
│   └── copias.py    Copias de seguridad diarias de la base de datos
├── amino/           Todo lo que habla con AltAmino
│   ├── api.py       Peticiones directas al servidor (lo que la librería no trae)
│   ├── eventos/     Qué hace el bot con cada evento de AltAmino: la clase Bigotes (bigotes.py)
│   │                repartida en envio, mensajes, miembros, moderacion, cuenta y vigilante
│   └── fotos.py     Descarga de las fotos de perfil para las tarjetas
├── sistemas/        La lógica de cada función, sin chat: economía, eventos (agenda), trivia,
│                    encuestas, sorteos, cumpleaños, matrimonio, normas, staff (equipo),
│                    bienvenidas, borrados, rankings, mantenimiento, servicios externos...
├── comandos/        Los comandos, un módulo por área (base, ayuda, comunidad, juegos,
│                    roleplay, actividades, economia, staff)
├── textos/          Lo que dice el bot, un módulo por área (los mismos que comandos/)
├── dibujo/          Estilo de los mensajes ([C], [B], marcos) y tarjetas como imagen (Pillow)
│   └── recursos/    Tipografías Nunito y Pixelify Sans (OFL) y texturas de Minetest (CC BY-SA 3.0)
└── datos/           Trivia, consejos, frases y normas en JSON: se amplían sin tocar código
datos/               La base de datos y sus copias (no se sube)
tests/               Pruebas sin conexión
docs/img/            Imágenes del README
.github/             Pruebas automáticas y plantillas
```

Una función nueva suele tocar cuatro sitios: su lógica en `sistemas/` (con sus propias
consultas a la base de datos mediante `db.fila`, `db.filas` y `db.ejecutar`), sus comandos en
`comandos/`, sus textos en `textos/` y, si necesita tablas nuevas, una migración al final de
`nucleo/db/migraciones.py`.

## Estilo

- Textos y comentarios en español.

## Nunca

- Subir tu `.env`.
- Poner correos, contraseñas o Device IDs en el código, issues o pull requests.
