"""Ajustes del bot que el staff cambia desde el chat con !config, guardados en la base de datos.

El .env queda para los secretos y el arranque (cuenta, comunidad, base de datos). Lo demás se
cambia aquí sin tocar el servidor.

Cada comunidad tiene los suyos: !config en Sonic no cambia nada en Minecraft. ajustes.de(com_id)
da los de una comunidad; si allí no se ha cambiado un ajuste, vale el general (el de antes de
haber varias comunidades), después el del .env y, si tampoco, su valor por defecto. Los de
GLOBALES son de la cuenta de Bigotes y valen lo mismo en todas.
"""

import re
from dataclasses import dataclass
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from bot.nucleo import prefijos
from bot.nucleo.config import Config
from bot.nucleo.temas import GENERICO, TEMAS

#prefijo de las claves en la tabla de ajustes
CLAVE = "config:"

SI = ("si", "sí", "1", "true", "on")
NO = ("no", "0", "false", "off")


@dataclass(frozen=True)
class Ajuste:
    descripcion: str
    #"si-no", "numero", "enlace", "zona", "texto", "tema" o "prefijo"
    tipo: str
    por_defecto: str
    #el campo de Config (.env) que hacía esto antes, si lo había
    campo_env: str | None = None


#los que no salen en !config: detalles técnicos que no hace falta tocar (siguen funcionando)
OCULTOS = {"ia-modelo"}
#los de la cuenta de Bigotes, no de una comunidad: la hora (una sola para todo el bot), la
#espera entre comandos (un solo contador) y el modelo de la IA
GLOBALES = {"zona-horaria", "espera", "ia-modelo"}


#los apartados de !config, en el orden en que salen: el submenú se abre con !config comunidad
GRUPOS = {"comunidad": "Comunidad", "bigotes": "Bigotes", "moderacion": "Moderación", "ia": "IA"}


def grupo_de(clave: str) -> str:
    """El apartado de !config donde sale cada ajuste."""
    if clave.startswith(("automod", "anti-raid")):
        return GRUPOS["moderacion"]
    if clave.startswith("ia"):
        return GRUPOS["ia"]
    if clave in ("tema", "bienvenida-chat", "bienvenida-muro", "responder-muro", "despedida", "normas",
                 "avisos-nivel", "avisos-logros"):
        return GRUPOS["comunidad"]
    return GRUPOS["bigotes"]


AJUSTES: dict[str, Ajuste] = {
    "prefijo": Ajuste("con qué empiezan los comandos de Bigotes aquí; vale uno de "
                      + " ".join(prefijos.SIMBOLOS)
                      + ", o una letra y uno, como b!. Si no lo cambias y otra cuenta responde a "
                      "comandos recientes de dos personas, pruebo automáticamente otro prefijo",
                      "prefijo", prefijos.INTERNO),
    "formato": Ajuste("usar los códigos de formato de Amino ([C], [B]...)", "si-no", "si", "formato"),
    "lineas-mensaje": Ajuste("cuántas líneas caben en un mensaje antes de que Amino lo corte con «…ver todo» "
                             "(si es más largo, lo mando en varios; 0: nunca partir)", "numero", "29"),
    "tarjetas": Ajuste("responder a !perfil, !top y !ship con una tarjeta como imagen", "si-no", "si",
                       "tarjetas"),
    "bienvenida-chat": Ajuste("dar la bienvenida en el chat a quien entra (el texto se cambia con "
                              "!bienvenida)", "si-no", "si"),
    "avisos-nivel": Ajuste("anunciar en el chat cuando alguien sube de nivel en AltAmino", "si-no", "si"),
    "avisos-logros": Ajuste("anunciar los logros y los premios del pase de temporada al conseguirlos (se "
                            "cobran igual)", "si-no", "si"),
    "bienvenida-muro": Ajuste("dar la bienvenida en el muro a quien entra en la comunidad", "si-no", "si",
                              "bienvenida_muro"),
    "despedida": Ajuste("despedirse en el chat cuando alguien se va", "si-no", "no", "despedida"),
    "espera": Ajuste("segundos que espera cada persona entre comandos (anti-spam)", "numero", "3",
                     "espera_comandos"),
    "zona-horaria": Ajuste("la hora de la comunidad (cumpleaños, !diario, misiones)", "zona",
                           "America/Bogota", "zona_horaria"),
    "tema": Ajuste("de qué va la comunidad: " + " o ".join(TEMAS) + " (cambia la moneda, la trivia, los "
                   "datos y los comandos que hay)", "tema", GENERICO),
    "normas": Ajuste("enlace al blog de las normas de la comunidad", "enlace", ""),
    "responder-muro": Ajuste("contestar a los comentarios del muro de Bigotes", "si-no", "si"),
    "titulos-amino": Ajuste("poner títulos de verdad de AltAmino a quien gana premios (Bigotes tiene que ser "
                            "curador o líder)", "si-no", "no"),
    "check-in": Ajuste("que Bigotes haga el check-in diario en sus comunidades (sube de nivel como un miembro "
                       "más)", "si-no", "si"),
    "seguir": Ajuste("que Bigotes siga a todos los miembros de la comunidad y a cada uno que entre (poco a "
                     "poco)", "si-no", "si"),
    "en-linea": Ajuste("que Bigotes salga en línea (punto verde) en las comunidades donde está", "si-no", "si"),
    "blog-bigotes": Ajuste("publicar el blog de Bigotes con todo lo que sabe hacer y tenerlo al día solo (lo "
                           "edita con cada versión o comando nuevo)", "si-no", "no"),
    "likes-blogs": Ajuste("dar «me gusta» a los blogs nuevos de la comunidad (como mucho 5 cada pocos minutos)",
                          "si-no", "no"),
    "salas": Ajuste("abrir la sala de proyección del chat y poner vídeos de YouTube con !poner (música o lo que "
                    "sea; cada móvil reproduce el vídeo)", "si-no", "no"),
    "aceptar-ascensos": Ajuste("aceptar solo las invitaciones del staff a curador o líder (nunca a agente)",
                               "si-no", "si"),
    #moderación: todo apagado de entrada; cada comunidad enciende lo que quiera
    "automod": Ajuste("vigilar los mensajes y avisar al staff de lo que no cumple las normas (los filtros de "
                      "abajo; el aviso llega al chat de !modlog)", "si-no", "no"),
    "automod-palabras": Ajuste("automod: palabras prohibidas (la lista se cambia con !filtro)", "si-no", "si"),
    "automod-enlaces": Ajuste("automod: enlaces a sitios que no están en !enlaces", "si-no", "no"),
    "automod-flood": Ajuste("automod: muchos mensajes seguidos o el mismo mensaje repetido", "si-no", "si"),
    "automod-menciones": Ajuste("automod: mencionar a mucha gente en un mensaje", "si-no", "si"),
    "automod-mayusculas": Ajuste("automod: mensajes largos escritos casi todo en mayúsculas", "si-no", "no"),
    "automod-recordar": Ajuste("automod: además de avisar al staff, recordarle la norma a quien escribió (en "
                               "el chat, respondiendo a su mensaje)", "si-no", "no"),
    "automod-borrar": Ajuste("automod: borrar al momento los mensajes con palabras prohibidas, enlaces no "
                             "permitidos, menciones masivas o flood (Bigotes tiene que ser curador o líder)",
                             "si-no", "no"),
    "automod-expulsar": Ajuste("automod: sacar del chat a las cuentas nuevas (menos de 3 días en la comunidad) "
                               "que hacen flood o mandan enlaces no permitidos: suelen ser bots de spam",
                               "si-no", "no"),
    "anti-raid": Ajuste("avisar al staff si entra mucha gente nueva en poco tiempo", "si-no", "no"),
    "anti-raid-silencio": Ajuste("anti-raid: poner en solo lectura unos minutos los chats públicos si hay un "
                                 "raid (solo puede en los chats donde Bigotes es anfitrión o coanfitrión)",
                                 "si-no", "no"),
    "anti-raid-minutos": Ajuste("anti-raid: cuántos minutos dura la solo lectura", "numero", "10"),
    "anti-raid-limite": Ajuste("anti-raid: cuántas personas nuevas en 10 minutos son demasiadas", "numero", "8"),
    "ia": Ajuste("contestar con IA a !bigotes y a las menciones (quien cuida del bot tiene que darle su "
                 "clave)", "si-no", "no"),
    "ia-limite": Ajuste("preguntas a la IA por persona y día", "numero", "15"),
    "ia-modelo": Ajuste("el modelo de IA que se usa", "texto", "openai/gpt-oss-120b"),
}


def _texto_env(valor) -> str:
    if isinstance(valor, bool):
        return "si" if valor else "no"
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor)


def validar(clave: str, valor: str) -> str | None:
    """El valor ya limpio si es válido para ese ajuste, o None si no lo es."""
    ajuste = AJUSTES[clave]
    valor = valor.strip()
    if ajuste.tipo == "si-no":
        if valor.lower() in SI:
            return "si"
        if valor.lower() in NO:
            return "no"
        return None
    if ajuste.tipo == "numero":
        try:
            numero = float(valor.replace(",", "."))
        except ValueError:
            return None
        return _texto_env(numero) if 0 <= numero <= 600 else None
    if ajuste.tipo == "enlace":
        return valor if valor.startswith(("http://", "https://")) and " " not in valor else None
    if ajuste.tipo == "texto":
        return valor if re.fullmatch(r"[\w.:/-]{1,80}", valor) else None
    if ajuste.tipo == "prefijo":
        return prefijos.valido(valor)
    if ajuste.tipo == "tema":
        return valor.lower() if valor.lower() in TEMAS else None
    if ajuste.tipo == "zona":
        try:
            ZoneInfo(valor)
        except (ZoneInfoNotFoundError, ValueError):
            return None
        return valor
    return None


class Ajustes:
    def __init__(self, db, config: Config | None = None, com_id=None):
        self._db = db
        self._config = config
        #la comunidad de estos ajustes (None: los generales)
        self.com_id = str(com_id) if com_id not in (None, "") else None

    def de(self, com_id) -> "Ajustes":
        """Los ajustes de una comunidad."""
        return Ajustes(self._db, self._config, com_id)

    def _clave(self, clave: str) -> str:
        """Dónde se guarda: config:302:ia en una comunidad, config:ia los generales."""
        if self.com_id and clave not in GLOBALES:
            return f"{CLAVE}{self.com_id}:{clave}"
        return CLAVE + clave

    def valor(self, clave: str) -> str:
        guardado = self._db.ajuste(self._clave(clave))
        if guardado is None and self._clave(clave) != CLAVE + clave:
            guardado = self._db.ajuste(CLAVE + clave)
        if guardado is not None:
            return guardado
        ajuste = AJUSTES[clave]
        if self._config is not None and ajuste.campo_env:
            return _texto_env(getattr(self._config, ajuste.campo_env))
        return ajuste.por_defecto

    def si(self, clave: str) -> bool:
        return self.valor(clave) == "si"

    def numero(self, clave: str) -> float:
        return float(self.valor(clave))

    def cambiado(self, clave: str) -> bool:
        """True si se cambió con !config (si no, vale el .env o el valor por defecto)."""
        return self._db.ajuste(self._clave(clave)) is not None

    def poner(self, clave: str, valor: str) -> str | None:
        """Guarda el ajuste. Devuelve el valor guardado, o None si no es válido."""
        limpio = validar(clave, valor)
        if limpio is not None:
            self._db.guardar_ajuste(self._clave(clave), limpio)
        return limpio

    def quitar(self, clave: str) -> None:
        """Vuelve al valor del .env o al de por defecto."""
        self._db.guardar_ajuste(self._clave(clave), None)


def pasar_a_comunidad(db, com_id) -> int:
    """Los ajustes generales de antes de haber varias comunidades pasan a ser de esta (la primera
    de BOT_COMUNIDAD_ID). Así lo que el staff de Minecraft configuró no se cuela en Sonic.
    Devuelve cuántos se pasaron; la segunda vez ya no hay ninguno."""
    pasados = 0
    for clave_db, valor in db.ajustes_que_empiezan(CLAVE).items():
        clave = clave_db[len(CLAVE):]
        if ":" in clave or clave in GLOBALES or clave not in AJUSTES:
            continue
        destino = f"{CLAVE}{com_id}:{clave}"
        if db.ajuste(destino) is None:
            db.guardar_ajuste(destino, valor)
        db.guardar_ajuste(clave_db, None)
        pasados += 1
    return pasados
