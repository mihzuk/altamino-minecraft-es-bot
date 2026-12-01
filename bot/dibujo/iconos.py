"""Iconos de pixel art dibujados aquí (no son de Mojang ni de Minetest).

Cada icono es (rejilla, paleta): una lista de filas de letras, y qué color es cada letra.
El punto es transparente. Se dibujan con piezas.dibujar_icono.
"""


def paleta(**colores):
    return {letra: color for letra, color in colores.items()}


#cada icono es una rejilla de letras; cada letra un color (el punto es transparente)
ESMERALDA = ([
    ".....kk.....",
    "....kGGk....",
    "...kGLGGk...",
    "..kGLLGGGk..",
    ".kGLGGGGGDk.",
    "kGGGGGGGGDDk",
    "kGGGGGGGDDDk",
    ".kGGGGGGDDk.",
    "..kGGGGDDk..",
    "...kGGDDk...",
    "....kDDk....",
    ".....kk.....",
], paleta(k=(11, 61, 30), G=(65, 205, 112), L=(168, 240, 192), D=(23, 153, 74)))

DIAMANTE = ([
    "............",
    "...kkkkkk...",
    "..kLLCCCCk..",
    ".kLLCCCCCCk.",
    "kLCCCCCCCDDk",
    "kkkkkkkkkkkk",
    ".kCCCCCCCDk.",
    "..kCCCCCDk..",
    "...kCCCDk...",
    "....kCDk....",
    ".....kk.....",
    "............",
], paleta(k=(11, 58, 58), C=(77, 232, 224), L=(201, 255, 249), D=(26, 167, 160)))

LIBRO = ([
    ".kkkkkkkkkk.",
    "kBBBBBBBBBWk",
    "kBLLLLLLLBWk",
    "kBBBBBBBBBWk",
    "kBBYYYYYBBWk",
    "kBBBBBBBBBWk",
    "kBBBBBBBBBWk",
    "kBBBBBBBBBWk",
    "kBBBBBBBBBWk",
    "kkkkkkkkkkWk",
    ".kWWWWWWWWWk",
    "..kkkkkkkkk.",
], paleta(k=(43, 24, 12), B=(139, 74, 43), L=(171, 104, 66), Y=(231, 196, 106), W=(242, 239, 230)))

_LINGOTE = [
    "............",
    "............",
    "............",
    "...kkkkkk...",
    "..kLLLLLLk..",
    ".kLMMMMMMDk.",
    "kMMMMMMMMDDk",
    "kMMMMMMMDDDk",
    "kkkkkkkkkkkk",
    "............",
    "............",
    "............",
]
ORO = (_LINGOTE, paleta(k=(90, 66, 6), L=(255, 243, 160), M=(245, 213, 59), D=(199, 154, 30)))
HIERRO = (_LINGOTE, paleta(k=(58, 58, 58), L=(255, 255, 255), M=(216, 216, 216), D=(156, 156, 156)))

#el gatito de Bigotes, por si no se puede descargar su foto de perfil
GATO = ([
    "..DO........OD..",
    "..OEO......OEO..",
    ".OOOODOOOODOOOO.",
    ".OOODOODDOODOOO.",
    ".OOOOOOOOOOOOOO.",
    ".OOGKGOOOOGKGOO.",
    ".OOGKGOOOOGKGOO.",
    ".DOOOOOOOOOOOOD.",
    ".OOOOWWPPWWOOOO.",
    ".OOOWWWWWWWWOOO.",
    ".DOOOWWWWWWOOOD.",
    ".OOOOOOOOOOOOOO.",
    "..OOOOOOOOOOOO..",
], paleta(O=(227, 154, 59), D=(168, 100, 31), E=(242, 167, 181), W=(247, 238, 220),
           G=(98, 217, 95), K=(22, 22, 22), P=(240, 136, 156)))


#un corazón de 12 x 11, dibujado aquí (lleno, o gris si la pareja no tiene futuro)
_CORAZON = [
    "..kkk..kkk..",
    ".kRRRkkRRRk.",
    "kRLLRRRRRRDk",
    "kRLRRRRRRRDk",
    "kRRRRRRRRRDk",
    ".kRRRRRRRDk.",
    "..kRRRRRDk..",
    "...kRRRDk...",
    "....kRDk....",
    ".....kk.....",
    "............",
]
CORAZON = (_CORAZON, paleta(k=(60, 8, 12), R=(222, 38, 48), L=(255, 168, 168), D=(150, 18, 28)))
CORAZON_GRIS = (_CORAZON, paleta(k=(40, 40, 40), R=(120, 120, 120), L=(190, 190, 190), D=(80, 80, 80)))


# ---------- insignias ----------

PICO = ([
    "...kkkkk....",
    "..kHHHHHk...",
    "...kkkkWHk..",
    "......kWkHk.",
    ".....kWk.kHk",
    "....kWk..kHk",
    "...kWk....k.",
    "..kWk.......",
    ".kWk........",
    "kWk.........",
    "kk..........",
    "............",
], paleta(k=(30, 30, 30), H=(118, 232, 226), W=(150, 108, 52)))

ESTRELLA = ([
    ".....kk.....",
    "....kYYk....",
    "....kYYk....",
    "kkkkYYYYkkkk",
    "kYYYYLYYYYYk",
    ".kYYLLYYYYk.",
    "..kYYYYYYk..",
    "..kYYYYYYk..",
    ".kYYYkkYYYk.",
    ".kYYk..kYYk.",
    "kYkk....kkYk",
    "kk........kk",
], paleta(k=(90, 66, 6), Y=(255, 214, 64), L=(255, 248, 196)))

RELOJ = ([
    "...kkkkkk...",
    "..kOOOOOOk..",
    ".kOYYYYYYOk.",
    "kOYYYkYYYYOk",
    "kOYYYkYYYYOk",
    "kOYYYkkkYYOk",
    "kOYYYYYYYYOk",
    "kOYYYYYYYYOk",
    ".kOYYYYYYOk.",
    "..kOOOOOOk..",
    "...kkkkkk...",
    "............",
], paleta(k=(70, 50, 8), O=(199, 154, 30), Y=(255, 236, 150)))

ANILLO = ([
    "....kkkk....",
    "...kCCCCk...",
    "...kCLCCk...",
    "....kCCk....",
    "...kkOOkk...",
    "..kOk..kOk..",
    ".kOk....kOk.",
    ".kOk....kOk.",
    ".kOk....kDk.",
    "..kOk..kDk..",
    "...kkDDkk...",
    "....kkkk....",
], paleta(k=(70, 50, 8), O=(245, 213, 59), D=(199, 154, 30), C=(77, 232, 224), L=(201, 255, 249)))

PASTEL = ([
    "............",
    "...Y..Y..Y..",
    "...W..W..W..",
    "..kkkkkkkk..",
    ".kWWWWWWWWk.",
    "kWWRWWWWRWWk",
    "kWWWWWRWWWWk",
    "kBBBBBBBBBBk",
    "kTTTTTTTTTTk",
    "kBBBBBBBBBBk",
    "kkkkkkkkkkkk",
    "............",
], paleta(k=(60, 34, 20), W=(250, 246, 240), R=(222, 38, 48), B=(168, 100, 50), T=(240, 220, 170),
          Y=(255, 200, 40)))

PLUMA = ([
    "..........kk",
    ".........kWk",
    "........kWWk",
    ".......kWWk.",
    "......kWLWk.",
    ".....kWLWk..",
    "....kWLWk...",
    "...kWLWk....",
    "..kWWWk.....",
    "..kLkk......",
    ".kLk........",
    "kk..........",
], paleta(k=(40, 40, 40), W=(245, 245, 245), L=(170, 170, 170)))

#los iconos por su nombre, para usarlos desde los JSON (por ejemplo, el icono de cada logro)
POR_NOMBRE = {
    "esmeralda": ESMERALDA, "diamante": DIAMANTE, "libro": LIBRO, "oro": ORO, "hierro": HIERRO,
    "corazon": CORAZON, "pico": PICO, "estrella": ESTRELLA, "reloj": RELOJ, "anillo": ANILLO,
    "pastel": PASTEL, "pluma": PLUMA, "gato": GATO,
}

HUEVO = ([
    "....kkkk....",
    "...kGGGGk...",
    "..kGGDGGGk..",
    "..kGGGGGGk..",
    ".kGDGGGGDGk.",
    ".kGGGGGGGGk.",
    ".kGGGDGGGGk.",
    ".kGGGGGGDGk.",
    "..kGDGGGGk..",
    "..kGGGGGGk..",
    "...kkkkkk...",
    "............",
], paleta(k=(20, 50, 20), G=(80, 180, 70), D=(30, 70, 30)))

TROFEO = ([
    "kkkkkkkkkkkk",
    "kYkYYYYYYkYk",
    "kYkYLYYYYkYk",
    ".kkYLYYYYkk.",
    "...kYYYYk...",
    "....kYYk....",
    ".....kk.....",
    ".....kk.....",
    "....kYYk....",
    "...kOOOOk...",
    "..kkkkkkkk..",
    "............",
], paleta(k=(90, 66, 6), Y=(255, 214, 64), L=(255, 248, 196), O=(199, 154, 30)))

POR_NOMBRE["huevo"] = HUEVO
POR_NOMBRE["trofeo"] = TROFEO

ESPADA = ([
    "..........kk",
    ".........kHk",
    "........kHHk",
    ".......kHHk.",
    "......kHHk..",
    ".kk..kHHk...",
    ".kWkkHHk....",
    "..kWkHk.....",
    "...kWk......",
    "..kWkWk.....",
    ".kWk.kk.....",
    ".kk.........",
], paleta(k=(30, 30, 30), H=(118, 232, 226), W=(150, 108, 52)))

HUEVO_DRAGON = ([
    "....kkkk....",
    "...kPPPPk...",
    "..kPKPPPPk..",
    "..kPPPPKPk..",
    ".kPPKPPPPPk.",
    ".kPPPPPKPPk.",
    ".kKPPPPPPPk.",
    ".kPPPKPPPKk.",
    "..kPPPPPPk..",
    "..kKPPPKPk..",
    "...kkkkkk...",
    "............",
], paleta(k=(10, 6, 14), P=(40, 22, 52), K=(190, 90, 240)))

POR_NOMBRE["espada"] = ESPADA
POR_NOMBRE["huevo_dragon"] = HUEVO_DRAGON
