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
2. Haz el cambio. Para añadir un comando, pon su texto en `bot/textos.py`,
   una función con `@comando("nombre")` en el módulo de su área dentro de `bot/comandos/`
   (comunidad, juegos, roleplay, actividades, economia o staff) y una línea en la ayuda.
   Si es solo para el staff, usa `@comando("nombre", solo_staff=True)` y ponlo en `SECCION_STAFF`.
   Las peticiones directas al servidor de AltAmino van en `bot/amino.py`, nunca sueltas.
3. Comprueba que todo pasa:
   ```bash
   python -m unittest
   ruff check .
   ```
4. Abre un pull request. GitHub Actions ejecuta las mismas pruebas solo.

Las pruebas simulan mensajes del servidor, así que no necesitan conexión ni credenciales.

## Estructura

```
main.py            Arranque del bot
bot/
├── config.py      Lectura de la configuración (.env)
├── textos.py      Textos que envía el bot y el prefijo de los comandos
├── comandos/      Los comandos, un módulo por área (base, ayuda, comunidad, juegos,
│                  roleplay, actividades, economia, staff)
├── amino.py       Peticiones directas al servidor de AltAmino (lo que la librería no trae)
├── copias.py      Copias de seguridad diarias de la base de datos
├── ajustes.py     Ajustes que el staff cambia con !config (guardados en la base de datos)
├── datos/         Trivia, consejos y frases en JSON: para ampliarlos no hace falta tocar código
├── eventos.py     Qué hace el bot con cada evento del chat
├── antispam.py    Límite de tiempo entre comandos
├── estilo.py      Piezas de estilo de los mensajes ([C], [B], marcos, viñetas)
├── trivia.py      Preguntas y partidas de la trivia de Minecraft
├── encuestas.py   Encuestas y votos, solo en memoria
├── ranking.py     Rankings de !top (los de AltAmino y los propios)
├── sorteos.py     Sorteos (se guardan en la base de datos)
├── bienvenidas.py Bienvenida en el muro a quien entra en la comunidad
├── roleplay.py    Frases del roleplay (!abrazar, !bailar...)
├── mantenimiento.py  Avisos de parada (!mantenimiento) y de vuelta, y la biografía
├── matrimonio.py  Propuestas de matrimonio pendientes, solo en memoria
├── economia.py    Materiales, botín y precios de la economía de esmeraldas
├── externo.py     Estado de servidores de Minecraft y versiones nuevas del juego
├── juegos.py      Juegos rápidos: !8ball, !ship y !ruleta
├── cumpleanos.py  Fechas de cumpleaños y a quién felicitar hoy
├── tiempo.py      Leer y escribir duraciones como 30m o 1h30m
├── tarjetas.py    Tarjetas como imagen de !perfil y !top, con aire de Minecraft (Pillow)
├── fotos.py       Descarga de las fotos de perfil para las tarjetas
├── recursos/      Tipografías Nunito y Pixelify Sans (OFL) y texturas de Minetest (CC BY-SA 3.0)
├── borrados.py    Mensajes borrados recientes, solo en memoria
└── db.py          Base de datos SQLite (se guarda en datos/, que no se sube)
tests/             Pruebas sin conexión
docs/img/          Imágenes del README
.github/           Pruebas automáticas y plantillas
```

## Estilo

- Textos y comentarios en español.

## Nunca

- Subir tu `.env`.
- Poner correos, contraseñas o Device IDs en el código, issues o pull requests.
