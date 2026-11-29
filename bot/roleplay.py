"""Roleplay en texto: abrazos, regalos y demás acciones con toque de Minecraft.

{de} es quien escribe el comando y {para} la mención de la otra persona (ya con su @). Cada acción tiene varias frases y
se elige una al azar.
"""

#acciones con otra persona: !abrazar @alguien
CON_MENCION = {
    "abrazar": ("le da un abrazo", [
        "{de} le da un abrazo enorme a {para}",
        "{de} abraza a {para} tan fuerte que casi suelta todos sus bloques",
        "{de} le da a {para} un abrazo cuadrado, como todo en este mundo",
    ]),
    "acariciar": ("le acaricia la cabeza", [
        "{de} acaricia la cabeza de {para}, como a un lobo domesticado",
        "{de} le da unas palmaditas en la cabeza a {para}",
        "{de} acaricia a {para} y le salen corazones, como a los animales al criarlos",
    ]),
    "chocar": ("chocan esos cinco", [
        "{de} y {para} chocan esos cinco",
        "{de} choca los cinco con {para} y suena como un bloque al romperse",
        "{de} y {para} chocan los puños, ¡equipo!",
    ]),
    "golpear": ("le da un golpe (de mentira)", [
        "{de} le da un golpe a {para} con una espada de madera",
        "{de} golpea a {para} con un pescado crudo. Dudoso, pero efectivo",
        "{de} le da un puñetazo a {para} como si fuera un tronco. No sale madera",
    ]),
    "regalar": ("le hace un regalo", [
        "{de} le regala un diamante a {para}",
        "{de} le regala a {para} una manzana dorada. ¡Qué detalle!",
        "{de} le da a {para} un cofre lleno de esmeraldas",
        "{de} le regala a {para} un ramo de amapolas recién cogidas",
    ]),
    "saludar": ("le saluda", [
        "{de} saluda a {para} desde lo alto de una torre",
        "{de} le dice hola a {para} agitando una antorcha",
        "{de} saluda a {para} como un aldeano: ¡hrmm!",
    ]),
    "pastel": ("comparte un pastel", [
        "{de} comparte un pastel con {para}",
        "{de} le pone un pastel delante a {para}. ¡Seis trozos para los dos!",
        "{de} y {para} se comen un pastel entero. La dieta empieza mañana",
    ]),
    "flecha": ("le dispara una flecha (de juguete)", [
        "{de} le dispara una flecha a {para}. ¡Está a salvo, era de juguete!",
        "{de} apunta con el arco a {para}... y la flecha acaba en un árbol",
        "{de} le dispara a {para} una flecha con una nota: «hola»",
    ]),
    "bola": ("le tira una bola de nieve", [
        "{de} le tira una bola de nieve a {para}. ¡Plof!",
        "{de} y {para} empiezan una guerra de bolas de nieve en la taiga",
        "{de} le lanza una bola de nieve a {para}, que la esquiva por un pelo",
    ]),
    "proteger": ("le protege de los creepers", [
        "{de} se pone delante de {para} y espanta a un creeper",
        "{de} le construye a {para} un refugio para pasar la noche",
        "{de} le da a {para} un escudo y una armadura de hierro",
    ]),
    "empujar": ("le da un empujoncito", [
        "{de} empuja a {para} a un lago. Por lo menos no era lava",
        "{de} le da un empujón a {para}, que cae sobre un bloque de slime y rebota",
        "{de} empuja a {para} hacia una montaña de paja",
    ]),
    "domesticar": ("intenta domesticarle", [
        "{de} le ofrece un hueso a {para}. Parece que funciona",
        "{de} intenta domesticar a {para} con un pescado. Le salen corazones",
        "{de} le pone un collar rojo a {para}. ¡Ahora sois amigos para siempre!",
    ]),
}

#acciones de uno mismo: !bailar (!minar y !pescar se guardan para la economía)
SIN_MENCION = {
    "bailar": ("se pone a bailar", [
        "{de} se pone a bailar al ritmo de un tocadiscos",
        "{de} baila como un loro junto a la máquina de discos",
        "{de} baila agachándose y levantándose, al estilo clásico",
    ]),
    "llorar": ("se pone a llorar", [
        "{de} llora como un ghast",
        "{de} se pone a llorar: se le ha caído el pico de diamante a la lava",
        "{de} llora porque un creeper le ha volado la casa",
    ]),
    "dormir": ("se va a dormir", [
        "{de} se mete en la cama y se salta la noche. Buenas noches",
        "{de} se queda dormido encima de una bala de paja",
        "{de} intenta dormir, pero hay monstruos cerca",
    ]),
    "comer": ("se pone a comer", [
        "{de} se come una tarta entera sin compartir",
        "{de} se come una zanahoria dorada y se siente invencible",
        "{de} se come un estofado de champiñones. Huele raro, pero está bueno",
    ]),
    "saltar": ("se pone a saltar", [
        "{de} salta de bloque en bloque sin caerse ni una vez",
        "{de} salta desde lo alto a un charco de agua. ¡Aterrizaje perfecto!",
        "{de} salta sobre un bloque de slime y sale volando",
    ]),
    "construir": ("se pone a construir", [
        "{de} se pone a construir una casa de madera de roble",
        "{de} construye un castillo enorme... de tierra",
        "{de} construye una granja automática que casi funciona",
    ]),
}

#lo que dice Bigotes si le hacen roleplay a él
A_BIGOTES = [
    "¡Miau! {de}, eso a un gato guardián no se le hace... bueno, vale, solo esta vez",
    "Bigotes mira a {de} fijamente durante diez segundos. Luego ronronea",
    "Bigotes acepta el gesto de {de} y vuelve a vigilar la entrada",
]


def comandos() -> list[str]:
    return [*CON_MENCION, *SIN_MENCION]
