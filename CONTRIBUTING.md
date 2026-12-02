# Contribuir

¡Gracias por querer mejorar el bot! Antes de nada, lee el [código de conducta](CODE_OF_CONDUCT.md).

## Formas de ayudar

- **Avisar de un fallo**: abre un issue con la plantilla «Algo no funciona».
- **Proponer una idea**: con la plantilla «Idea o comando nuevo». Las ideas van al
  [tablero](https://github.com/users/mihzuk/projects/8).
- **Preguntar**: con la plantilla «Pregunta», por ejemplo para montar Bigotes en tu comunidad.
- **Escribir código**: los issues con la etiqueta `good first issue` son buenos para empezar.
  Haz un fork, una rama, el cambio con sus pruebas y un pull request (los pasos, abajo).

Los problemas de seguridad nunca en un issue público: lee [SECURITY.md](SECURITY.md).

## Preparar el entorno

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Hacer un cambio

1. Crea una rama desde `main`: `git switch -c mi-cambio`.
2. Haz el cambio en la carpeta de su área, dentro de `bot/funciones/`: el texto en `textos.py`,
   una función con `@comando("nombre")` en `comandos.py` y una línea en la ayuda
   (`bot/funciones/ayuda/textos.py`). Si es solo para el staff, usa
   `@comando("nombre", solo_staff=True)` y ponlo en `SECCION_STAFF`.
   Las peticiones directas al servidor de AltAmino van en `bot/amino/api.py`, nunca sueltas.
3. Añade sus pruebas en la misma área dentro de `tests/` (por ejemplo `tests/funciones/clanes/`)
   y comprueba que todo pasa:
   ```bash
   python -m unittest
   ruff check .
   mypy
   coverage run -m unittest && coverage report   # que no baje del 90 %
   ```
   Para probar solo un área: `python -m unittest discover -s tests/funciones/clanes -t .`
4. Haz el commit empezando por su tipo ([Conventional Commits](https://www.conventionalcommits.org/es/)),
   con la descripción en español, pensada para leerse como novedad:
   - `feat: Bigotes da like a los blogs nuevos`: una función nueva (sube la versión: 1.**1**.0)
   - `fix: el ahorcado ya acepta tildes`: un arreglo (1.0.**1**)
   - `docs:`, `refactor:`, `test:`, `ci:` o `chore:`: lo que no cambia lo que hace el bot (no sube la versión)
   - `feat!:` o una línea `BREAKING CHANGE:` si algo deja de funcionar como antes (**2**.0.0)

   Si el cambio resuelve un issue, añade una línea al final del commit con `Closes #12`
   (la palabra en inglés es la que entiende GitHub): al llegar a `main`, el issue se cierra solo
   y pasa a «Hecho» en el [tablero](https://github.com/users/mihzuk/projects/8).
5. Abre un pull request. GitHub Actions ejecuta las mismas pruebas solo.

Las pruebas simulan mensajes del servidor, así que no necesitan conexión ni credenciales. Lo que
comparten (bases de datos en memoria, el contexto de un comando, AltAmino de mentira) está en
`tests/ayudantes.py`.

## Despliegue

El bot en vivo se despliega desde la rama **`production`**, nunca desde `main`:

```
push a main ──► GitHub Actions comprueba, cada cosa en paralelo:
                  · ruff y actionlint (estilo del código y de los workflows)
                  · mypy (tipos)
                  · pruebas en Linux 3.11 y 3.13 y en Windows 3.13
                  · cobertura: las pruebas recorren al menos el 90 % del código
                  · pip-audit: ninguna librería con fallos de seguridad conocidos
                  · arranque desde cero, como alguien nuevo con el README
                  · la imagen Docker se construye y arranca
                   ├── todo pasa ──► Actions avanza production a ese commit ──► se despliega
                   └── algo falla ──► production no se toca: el bot sigue con la versión buena
```

Aparte, CodeQL analiza la seguridad del código en cada push y una vez por semana (los avisos
salen en la pestaña Security), y Dependabot propone cada mes las versiones nuevas de las
librerías, de las actions y de la imagen de Python.

- Nadie hace push a `production` a mano: la mueve el último paso del workflow («Pasar a
  production»), y solo hacia delante. `mypy` revisa los tipos (la configuración está en
  `pyproject.toml`): un tipo mal puesto también frena el despliegue. Está protegida contra force push y contra borrarla.
- Para volver a una versión anterior, revierte el commit en `main` (`git revert`): pasa las
  pruebas y llega a `production` como cualquier otro cambio.

## Tablero

Lo pendiente está en el [tablero de Bigotes](https://github.com/users/mihzuk/projects/8), en tres
columnas: **Ideas**, **Haciendo** y **Hecho**. Cada tarjeta es un issue: las ideas nuevas se
proponen con la plantilla «Idea o comando nuevo» y los fallos con «Algo no funciona». Si quieres
ponerte con una, dilo en su issue para no hacer el mismo trabajo dos veces.

## Versiones

Las versiones salen solas de los commits, con [release-please](https://github.com/googleapis/release-please)
(`.github/workflows/versiones.yml`):

```
commits feat:/fix: en main ──► release-please abre o actualiza el pull request «chore: versión X.Y.Z»
                                 (sube el número en pyproject.toml y escribe el CHANGELOG.md)
fusionar ese pull request   ──► etiqueta vX.Y.Z + Release de GitHub con las novedades
```

El número sale en `!estado` (lo lee `bot/version.py` de `pyproject.toml`). No se cambia a mano.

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
├── funciones/       Una carpeta por área, con todo lo suyo dentro:
│   │                comandos.py (los !comandos), textos.py (lo que dice el bot) y su lógica
│   ├── comunidad/   reglas, staff, gracias, cumpleaños, rankings, logros, bienvenidas
│   ├── perfil/      la tarjeta de perfil y cómo se personaliza
│   ├── economia/    esmeraldas, tienda y mercado (granja/ y expediciones/ aparte)
│   ├── juegos/      trivia, juegos rápidos, !server, !wiki y !nether
│   ├── mesa/        juegos para dos; partidas/ es el motor (ajedrez, dominó...)
│   ├── casino/  coleccion/  jefes/  clanes/  temporada/  gatito/  roleplay/
│   ├── eventos/     encuestas, sorteos, recordatorios, eventos, reto semanal y resumen
│   ├── utilidades/  IA, afk, citas, tags y sugerencias
│   ├── moderacion/  automod, anti-raid y borrados
│   ├── staff/       !config, !chats, estadísticas y mantenimiento
│   ├── cuenta/      lo que hace Bigotes con su cuenta: check-in, seguir, ascensos, muro
│   └── ayuda/       !ayuda y los primeros pasos
├── comandos/        El registro: base.py (el contexto, @comando) y el que importa cada área
├── textos/          base.py (lo común) y el que junta los textos de todas las áreas
├── dibujo/          Estilo de los mensajes (estilo.py: vestir, partir...) y tarjetas (Pillow)
│   └── recursos/    Tipografías Nunito y Pixelify Sans (OFL) y texturas de Minetest (CC BY-SA 3.0)
└── datos/           Lo que dice Bigotes en JSON, para ampliarlo sin tocar código
    ├── logros.json  Lo común a todas las comunidades
    └── temas/       Un tema por carpeta (minecraft, sonic, generico): su tema.json, trivia,
                     consejos, frases... _plantilla/ explica cómo crear uno nuevo
datos/               La base de datos y sus copias (no se sube)
tests/               Pruebas sin conexión, con las mismas carpetas que el código (funciones/, nucleo/...)
docs/img/            Imágenes del README
.github/             Pruebas automáticas y plantillas
```

Una función nueva va en su carpeta de `funciones/`: la lógica (con sus propias consultas a la
base de datos mediante `db.fila`, `db.filas` y `db.ejecutar`), sus comandos en `comandos.py` y
sus textos en `textos.py`. Si es un área nueva, se añade su import en `bot/comandos/__init__.py`
y en `bot/textos/__init__.py`. Si necesita tablas nuevas, una migración al final de
`nucleo/db/migraciones.py`.

## Temas y mundos

Cada comunidad tiene un tema (`bot/nucleo/temas.py`). Dos reglas para que todo siga siendo de
cualquier tema:

- **Un comando de un mundo concreto lo dice al registrarse**: `@comando("nether", mundo="minecraft")`.
  Sin `mundo`, el comando es general y sale en todas las comunidades. Las secciones de `!ayuda`
  que se quedan sin comandos en un tema desaparecen solas.
- **Los textos se escriben con «esmeraldas»** (y «Minecraft» o «creeper» donde haga falta): el
  tema de cada comunidad los cambia al enviarlos (`Tema.adaptar`). Lo que no sea un texto fijo,
  como preguntas o frases, va en los JSON de cada tema, nunca en el código.

## Estilo

- Textos y comentarios en español.

## Nunca

- Subir tu `.env`.
- Poner correos, contraseñas o Device IDs en el código, issues o pull requests.
