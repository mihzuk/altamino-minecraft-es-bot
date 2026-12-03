# Crear un tema para tu comunidad

Un tema es lo que hace que Bigotes hable de lo que toca en cada comunidad: su moneda, su trivia,
sus datos curiosos, sus frases. Crear uno no necesita programar:

1. Copia esta carpeta y ponle el nombre del tema, en minúsculas y sin espacios:
   `bot/datos/temas/pokemon/`. Las carpetas que empiezan por `_` (como esta) no son temas.
2. Rellena los archivos (abajo se explica cada uno). Los de esta plantilla traen unos pocos
   ejemplos; cuantos más pongas, menos se repite Bigotes.
3. Comprueba que todo está bien con `python -m unittest tests.nucleo.test_temas`: las pruebas
   revisan que el tema trae todos sus archivos y con el formato correcto.
4. En la comunidad, el staff escribe `!config tema pokemon`.

## Los archivos

| Archivo | Qué lleva |
|---|---|
| `tema.json` | El nombre, la moneda, las palabras que se cambian y los alias (ver abajo) |
| `trivia.json` | Preguntas de `!trivia`: `categoria`, `pregunta`, `correcta` y tres `incorrectas`. Con `!trivia <categoria>` salen solo las de esa categoría |
| `curiosidades.json` | Datos curiosos de `!dato` y del dato del día |
| `consejos.json` | Consejos de `!consejo` |
| `dilemas.json` | Parejas de opciones para `!queprefieres` |
| `palabras.json` | Palabras sueltas del `!ahorcado` (sin espacios; las tildes valen) |
| `reglas.json` | Las normas de siempre de `!reglas` (el staff luego las cambia con `!regla`) |
| `muro.json` | Lo que contesta Bigotes en su muro. `{nombre}` es quien comentó |
| `juegos.json` | Respuestas de `!8ball`, premios de `!ruleta` (con su `peso`: cuanto más, más sale), frases de `!ship` (desde qué porcentaje), lo que hace la mascota con `!mascota` y, si quieres, los nombres de los 6 símbolos de `!tragaperras` en `simbolos_tragaperras` (del mejor al peor; el último es la «bomba»). Sin ellos salen los de siempre: Diamante, Estrella, Corona, Campana, Cereza y Bomba |
| `roleplay.json` | Las frases de cada acción (`!abrazar`, `!bailar`...). `{de}` es quien lo hace y `{para}`, a quien. Tienen que estar todas las acciones de la plantilla |
| `personalidad.txt` | Cómo habla Bigotes con la IA (`!bigotes`). Deja las normas del final tal cual |

## Archivos que dan funciones (opcionales)

Algunas funciones solo están en los temas que traen sus datos. Si tu tema trae el archivo, tu
comunidad tiene la función; si no, no sale ni en `!ayuda`:

| Archivo | Función |
|---|---|
| `retos.json` | El reto semanal (`!desafio`, `!entregar`, `!votarreto`): `{"temas": [...]}`, uno por semana |
| `mobs.json` | La colección (`!explorar`, `!coleccion`, `!mob`, `!adivina`...): personajes, criaturas o lo que se coleccione en tu comunidad. Cada uno: `clave` (única, también entre temas), `nombre`, `rareza` (`comun`, `poco_comun`, `raro`, `epico` o `legendario`; al menos uno de cada), `lugar` (el paisaje de su tarjeta), un `dato` curioso y su cara en un `dibujo` de 8 × 8 con sus `colores`. Si en tu tema no se llaman «mobs», añade `"mobs": "personajes"` y `"mob": "personaje"` a las `palabras` |
| `jefes.json` | Los jefes del chat (`!atacar`, `!jefe`, `!top-jefes`). Cada uno: `clave` (única, también entre temas), `nombre`, `lugar` (el paisaje de su tarjeta: los de `bot/dibujo/escenas.py`), `vida` y `premio` por persona, `peso` (lo fácil que es que salga), su cara en un `dibujo` de 8 × 8 letras con sus `colores` (`.` es transparente) y sus frases: `aparece`, `contraataque`, `huye` y `vencido`. Mira el de `sonic` |

Bigotes lo llama «reto creativo» y al ganador, «Artista de la semana». Si en tu comunidad tiene otro
nombre, ponlo en `palabras` de `tema.json`: por ejemplo `"reto creativo": "reto de fanart"` (mira el
`tema.json` de `sonic`, o el de `minecraft`, que lo convierte en «reto de construcción»).

## tema.json

```json
{
  "nombre": "Pokémon",
  "mundos": [],
  "moneda": {"singular": "pokécuarto", "plural": "pokécuartos", "masculina": true},
  "palabras": {"Domador de monstruos": "Domador del Team Rocket", "reto creativo": "reto de dibujo"},
  "alias": {"pokécuartos": "esmeraldas", "top-pokécuartos": "top-esmeraldas"},
  "presentacion": "También tengo trivia Pokémon, juegos para dos, casino, clanes y eventos.",
  "creditos": "Pokémon es de Nintendo, Game Freak y The Pokémon Company: no soy un proyecto oficial suyo."
}
```

- **moneda**: Bigotes escribe siempre «esmeraldas» y aquí se cambia por la de tu comunidad.
  `masculina` es para que cambie bien «las esmeraldas» por «los pokécuartos». No puede llamarse
  como un comando que ya exista (`!monedas` ya es del staff).
- **palabras**: el sabor de tu comunidad. Bigotes habla en neutro («Leyenda viviente», «Domador de
  monstruos», «reto creativo») y aquí cambias las frases que quieras por las de tu mundo, en todo lo
  que dice (también en la tienda y en los títulos). No hace falta ninguna: sin palabras, Bigotes se
  queda en neutro. Mira el `tema.json` de `minecraft` y el de `sonic` para ver ejemplos.
- **alias**: para que `!pokécuartos` funcione igual que `!esmeraldas`.
- **mundos**: los comandos de un mundo concreto que tiene tu tema. `["minecraft"]` le da también
  `!nether`, `!minar`, la colección de mobs y los jefes. Vacío: solo lo general.
- **presentacion**: una frase sobre lo que hay en tu comunidad, para el blog de Bigotes.
- **creditos**: de quién son los nombres o datos de tu mundo y que Bigotes no es oficial. Sale en
  los créditos del blog.
