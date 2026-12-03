# Novedades

Todo lo que cambia en Bigotes, versión a versión.

## [1.3.0](https://github.com/mihzuk/altamino-minecraft-es-bot/compare/v1.2.2...v1.3.0) (2026-12-03)


### Novedades

* la sala de proyección pide que Bigotes sea anfitrión o coanfitrión ([52d1be0](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/52d1be06beda4c8d114e10be821f62e025d07c04))
* quitar vídeos de la cola y cerrar la sala sola si no suena nada ([51dc5cf](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/51dc5cfa6a0041e0771462c68538c484098b367b))
* respuestas de la sala de proyección con la estética de Bigotes ([fafa992](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/fafa992992bfe3dc4c9e2a7dcb3820faea177a68))
* sala de proyección con vídeos de YouTube ([1587048](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/15870482b8d64b19a05cce825d07f5743b969abb))
* sala de proyección con vídeos de YouTube ([70d88fd](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/70d88fde827c17bed424ad02ef7bcff2842a5841))


### Arreglos

* avisar al arrancar si dos comandos tienen el mismo nombre ([f6318d9](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/f6318d92637fa971bd5801cf6d22e54a99930ad5))

## [1.2.2](https://github.com/mihzuk/altamino-minecraft-es-bot/compare/v1.2.1...v1.2.2) (2026-12-02)


### Arreglos

* permitir publicar manualmente imagen de versión ([#19](https://github.com/mihzuk/altamino-minecraft-es-bot/issues/19)) ([844bdfa](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/844bdfa3a6286c951e0c485b2662e8e0beb1665d))

## [1.2.1](https://github.com/mihzuk/altamino-minecraft-es-bot/compare/v1.2.0...v1.2.1) (2026-12-02)


### Arreglos

* Reduce la deuda técnica detectada por CodeQL: desacopla los paneles temáticos, registra fallos recuperables, tipa las jugadas de dominó y ocho loco, y limpia los imports de producción y pruebas ([#16](https://github.com/mihzuk/altamino-minecraft-es-bot/pull/16)).

## [1.2.0](https://github.com/mihzuk/altamino-minecraft-es-bot/compare/v1.1.0...v1.2.0) (2026-12-02)


### Novedades

* Las imágenes generadas respetan el tema de cada comunidad: Minecraft conserva su estilo de bloques e inventario, Sonic usa sus fondos y elementos arcade, y el tema genérico presenta un diseño neutral. Esto incluye las tarjetas de `!perfil`, los rankings, el resumen semanal, `!ship`, la colección y los jefes. Los fondos elegidos para un perfil se conservan ([8ab2497](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/8ab2497975b7075a4ed6cb9a416ca014a58ab9bd)).

### Rendimiento

* Si el evento no incluye el nivel de AltAmino, Bigotes lo consulta en segundo plano para que esa petición de red no retrase el comando.
* La señal de escritura del bot empieza mientras se ejecutan las consultas que el comando ya necesita, reduciendo la espera percibida en respuestas como `!perfil`.

### Diagnóstico

* El registro de depuración indica el comando procesado, la comunidad y el tiempo transcurrido en milisegundos para ayudar a localizar demoras.

## [1.1.0](https://github.com/mihzuk/altamino-minecraft-es-bot/compare/v1.0.0...v1.1.0) (2026-12-02)


### Novedades

* Bigotes atiende varias comunidades a la vez, cada una con sus propios ajustes y normas ([3888549](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/38885492241c62792ae3547cf18fd52100a8f796))
* Bigotes en varias comunidades, cada una con su tema ([2b87e54](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/2b87e5462edadc0e71f486937a39b66f0d1dfd4f))
* Bigotes en varias comunidades, cada una con su tema ([2b87e54](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/2b87e5462edadc0e71f486937a39b66f0d1dfd4f))
* Bigotes publica un blog con todo lo que sabe hacer y lo mantiene al día con cada versión ([0f94619](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/0f9461988f8b595ae2dd8efcfb66182e5f47da3d)), closes [#4](https://github.com/mihzuk/altamino-minecraft-es-bot/issues/4)
* cada comunidad elige su tema con !config tema (Minecraft o Sonic): moneda, datos y comandos propios ([b5ebfde](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/b5ebfde7f6ad090ccfc4e4b8c1c8f70aa2fd58c4))
* colección de personajes de Sonic (31, de Flicky a Super Sonic) con sus caras en píxeles ([5cd5390](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/5cd539052045e0df6dcaa916c4f113f213dbdd11))
* completar los ajustes de comunidad en !config ([#10](https://github.com/mihzuk/altamino-minecraft-es-bot/issues/10)) ([6219b44](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/6219b4491409e46de6155eee2ff140c71adf516f))
* el reto semanal también en Sonic (fanart) y en el tema genérico (reto creativo) ([3874fec](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/3874fec08576437cde56305fe7d55f94a21338f3))
* jefes de Sonic (Eggman, Chaos, Metal Sonic, Death Egg Robot e Infinite) con sus paisajes ([a60eec7](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/a60eec73b35cb3e3e7558fbc6e01083745048c43))


### Arreglos

* la base de datos vuelve a llamarse datos/bot.db sin perder lo guardado desde el 29/11 ([27de38c](https://github.com/mihzuk/altamino-minecraft-es-bot/commit/27de38c29642a3c7c29539fe34bf1cdb2f62e7b7))

## 1.0.0 (2026-12-01)

La primera versión con número: todo lo que Bigotes sabe hacer hasta hoy.

### Comunidad

* Bienvenida en el chat y en el muro de quien entra, con las normas, el staff y por dónde empezar
* `!reglas` y `!staff`, `!perfil` como tarjeta, `!logros`, `!gracias`, `!cumple` y los rankings `!top-*`
* Entra solo a los chats a los que le invitan: públicos, grupos privados y privados de dos
* Sigue a todos los miembros, poco a poco, y a cada uno que entra
* Etiqueta de verdad a quien nombra y destaca en negrita los comandos y los números

### Juegos

* `!trivia` de Minecraft por temas, `!ahorcado`, `!encadenada` y `!queprefieres`
* Juegos para dos con `!reto`: ajedrez, damas, dominó, ocho loco, duelo, tres en raya y conecta 4
* Casino de esmeraldas, `!ship`, `!8ball`, `!server`, `!wiki` y `!nether`

### Economía y roleplay

* Esmeraldas con `!diario`, `!minar`, `!pescar` y `!talar`, recetas, misiones, tienda y mercado
* Roleplay con mención, `!casarse` y `!bloquear`

### Eventos y utilidades

* Encuestas, sorteos, recordatorios, eventos con aviso, reto semanal de construcción y resumen del domingo
* `!bigotes` con IA (opcional), `!afk`, `!cita`, `!sugerir` y los tags del staff

### Staff y moderación

* `!config` con todos los ajustes a la vista, `!chats` para sacar a Bigotes de los chats, `!estado` y `!mantenimiento`
* Automod (palabras, enlaces, flood, menciones y mayúsculas) y anti-raid, apagados hasta que el staff los encienda
* Acepta solo los ascensos a curador o líder, nunca a agente ni a dueño
* Check-in y lotería diarios, «me gusta» a los blogs nuevos (opcional) y respuestas en su muro
