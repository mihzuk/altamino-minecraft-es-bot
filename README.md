<h1 align="center">
  <img src="docs/img/logo.svg" alt="" width="140">
  <br>
  Bot Minecraft ES
</h1>

<p align="center">El bot de la comunidad <a href="https://altamino.top/c/MinecraftES">Minecraft ES</a> de <a href="https://altamino.top/">AltAmino</a>.</p>

<p align="center">
  <a href="https://altamino.top/c/MinecraftES"><img src="https://img.shields.io/badge/%C3%BAnete%20a%20la%20comunidad-Minecraft%20ES-5fa53b?style=flat-square" alt="Únete a la comunidad Minecraft ES"></a>
  <a href="https://github.com/mihzuk/altamino-minecraft-es-bot/actions/workflows/pruebas.yml"><img src="https://github.com/mihzuk/altamino-minecraft-es-bot/actions/workflows/pruebas.yml/badge.svg?branch=main" alt="Pruebas"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+"></a>
  <a href="https://github.com/altamino/altamino.py"><img src="https://img.shields.io/badge/hecho%20con-altamino.py-8b5cf6?style=flat-square" alt="Hecho con altamino.py"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licencia-MIT-5fa53b?style=flat-square" alt="Licencia MIT"></a>
</p>

---

- **Útil**: reglas, consejos de Minecraft y bienvenida automática a quien entra al chat
- **Sin spam**: cada usuario espera unos segundos entre comandos
- **Estable**: se reconecta solo si se cae la conexión
- **Fácil de ampliar**: añadir un comando es tocar dos archivos

## Conoce a Bigotes

<img src="docs/img/bigotes.svg" alt="Bigotes, el gato guardián" width="120" align="right">

Bigotes es el gato guardián de la comunidad. Da la bienvenida a quien llega, recuerda las reglas, reparte consejos de Minecraft y, como buen gato, mantiene a los creepers bien lejos.

En AltAmino lo encontrarás como **Bigotes Bot**. Salúdalo con `!ayuda`.

<br clear="right">

## Inicio rápido

```powershell
git clone https://github.com/mihzuk/altamino-minecraft-es-bot.git
cd altamino-minecraft-es-bot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python main.py
```

Antes de arrancar, pon el correo y la contraseña de la cuenta del bot en `.env`. Las demás opciones están explicadas en [`.env.example`](.env.example).

Necesitas Python 3.11 o superior y una cuenta de AltAmino para el bot, unida a los chats donde debe responder.

## Comandos

| Comando | Qué hace |
|---|---|
| `!ayuda` | El menú. Cada sección tiene su comando: `!ayuda-comunidad`, `!ayuda-juegos` y `!ayuda-eventos`. `!ayuda trivia` explica un comando |
| `!reglas` | Reglas de la comunidad |
| `!consejo` | Un consejo aleatorio de Minecraft |
| `!dado` | Tira un dado del 1 al 6 |
| `!creeper` | Llama a un creeper (tranquilo, Bigotes te protege) |
| `!trivia` | Una pregunta de Minecraft: el primero que acierte se lleva el punto |
| `!top-rep` | Ranking de reputación de AltAmino como tarjeta, con las fotos de perfil. También `!top-actividad`, `!top-dia`, `!top-check` (días de check-in), `!top-quiz`, `!top-trivia`, `!top-mensajes` y `!top-gracias` |
| `!encuesta` | `!encuesta ¿Mejor bioma? / Jungla / Desierto` abre una encuesta. Se vota con `!votar 1`, se mira con `!resultados` y se cierra con `!cerrar` (o sola a los 10 minutos) |
| `!participar` | Te apunta al sorteo del chat. `!sorteo` muestra el premio, los participantes y cuánto falta |
| `!recordar` | `!recordar 30m regar el trigo` y Bigotes te menciona cuando toque. `!recordatorios` muestra los tuyos y `!olvidar 1` quita uno |
| `!gracias` | `!gracias @alguien` le da un punto de agradecimiento (también vale `!rep`). Hasta 3 al día, a personas distintas. Salen en `!perfil` y en `!top-gracias` |
| `!cumple` | `!cumple 15/03` guarda tu cumpleaños (solo el día y el mes) y Bigotes te felicita ese día en el chat donde lo pusiste. `!cumples` muestra los de la semana |
| `!perfil` | Tu ficha como tarjeta: foto, nivel y reputación de AltAmino, mensajes y aciertos de trivia. Con `@alguien`, la suya. `!perfil texto` la da escrita |

Líderes y curadores tienen su propia ayuda, `!ayuda-staff`, y además `!estado`, para ver cómo está funcionando el bot; `!borrados`, para ver los mensajes borrados de la última hora en ese chat, y `!sorteo 30m premio` para abrir un sorteo (`!sortear` lo termina antes de tiempo). Los mensajes borrados solo se guardan en memoria y nunca se escriben en disco.

Cuando alguien entra en la comunidad, Bigotes le deja un comentario de bienvenida en el muro de su perfil (lo revisa cada 5 minutos). Se desactiva con `BOT_BIENVENIDA_MURO=no` en `.env`.

## Contribuir

Las ideas y los fallos van en [issues](https://github.com/mihzuk/altamino-minecraft-es-bot/issues/new/choose). Para mandar cambios, lee [CONTRIBUTING.md](CONTRIBUTING.md).

## Créditos

- Texturas de las tarjetas: [Minetest Game](https://github.com/minetest/minetest_game), bajo
  [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Autores de cada textura en
  [`bot/recursos/texturas/CREDITOS.md`](bot/recursos/texturas/CREDITOS.md).
- Tipografías: [Nunito](https://github.com/googlefonts/nunito) y
  [Pixelify Sans](https://github.com/eifetx/Pixelify-Sans), bajo la licencia SIL Open Font
  License 1.1.

## Licencia

[MIT](LICENSE). Bot hecho por la comunidad: no es un proyecto oficial de AltAmino ni está afiliado a Mojang o Microsoft.
