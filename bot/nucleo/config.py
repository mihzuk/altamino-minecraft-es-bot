"""Configuración leída de variables de entorno o de un archivo .env."""

import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

#dónde se guarda la base de datos si BOT_DB está vacío
RUTA_DB = os.path.join("datos", "bot.db")
#del 29/11 al 01/12/2026 (al reorganizar en paquetes) se guardó por error con este nombre
RUTA_DB_ERRONEA = os.path.join("datos", "bot.nucleo.db")


def cargar_env(ruta: str = ".env") -> None:
    """Carga un archivo .env sencillo (CLAVE=valor) sin sobrescribir variables existentes."""
    if not os.path.exists(ruta):
        return
    with open(ruta, encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            valor = valor.strip()
            #si alguien pone el valor entre comillas, se las quito
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
                valor = valor[1:-1]
            os.environ.setdefault(clave.strip(), valor)


def _zona(nombre: str, por_defecto: str) -> str:
    valor = os.environ.get(nombre, "").strip() or por_defecto
    try:
        ZoneInfo(valor)
    except (ZoneInfoNotFoundError, ValueError):
        raise SystemExit(f"{nombre} no es una zona horaria válida: '{valor}'. "
                         "Usa una como America/Bogota o Europe/Madrid") from None
    return valor


def _numero(nombre: str, por_defecto: float) -> float:
    valor = os.environ.get(nombre, "").strip()
    if not valor:
        return por_defecto
    try:
        return float(valor)
    except ValueError:
        raise SystemExit(f"{nombre} tiene que ser un número, y vale '{valor}'") from None


@dataclass(frozen=True)
class Config:
    """La configuración de arranque. comunidad_id es BOT_COMUNIDAD_ID tal cual: una comunidad
    (302), varias separadas por comas (302,150) o vacío (cualquiera donde esté)."""

    email: str
    password: str
    device_id: str | None
    comunidad_id: str
    #segundos que tiene que esperar cada usuario entre comandos
    espera_comandos: float = 3.0
    #IDs de usuario con permisos de staff aunque no sean líderes ni curadores
    staff_ids: frozenset[str] = frozenset()
    #dónde se guarda la base de datos
    ruta_db: str = RUTA_DB
    #usar los códigos de formato de Amino ([C], [B]...) en los mensajes
    formato: bool = True
    #responder a !perfil y !top con una tarjeta como imagen (si no, con texto)
    tarjetas: bool = True
    #dar la bienvenida en el muro a quien entra en la comunidad
    bienvenida_muro: bool = True
    #despedirse en el chat cuando alguien se va (apagado: en chats con mucho movimiento cansa)
    despedida: bool = False
    #la hora de la comunidad, para cumpleaños, !diario y misiones (en un servidor suele ser UTC)
    zona_horaria: str = "America/Bogota"
    #la IA (opcional): la clave de la API y su dirección (por defecto, Groq). La clave es secreta:
    #solo va en el .env del servidor
    ia_clave: str = ""
    ia_url: str = "https://api.groq.com/openai/v1/chat/completions"

    @property
    def comunidades(self) -> tuple[str, ...]:
        """Las comunidades de BOT_COMUNIDAD_ID, en su orden (la primera es la principal)."""
        return tuple(c.strip() for c in str(self.comunidad_id).split(",") if c.strip())

    def atiende(self, com_id) -> bool:
        """Si Bigotes trabaja en esa comunidad (sin BOT_COMUNIDAD_ID, en todas)."""
        return not self.comunidades or str(com_id) in self.comunidades

    @classmethod
    def desde_entorno(cls) -> "Config":
        cargar_env()
        staff = os.environ.get("BOT_STAFF_IDS", "")
        return cls(
            email=os.environ.get("BOT_EMAIL", ""),
            password=os.environ.get("BOT_PASSWORD", ""),
            device_id=os.environ.get("BOT_DEVICE_ID") or None,
            comunidad_id=os.environ.get("BOT_COMUNIDAD_ID", ""),
            espera_comandos=_numero("BOT_ESPERA_SEGUNDOS", 3.0),
            staff_ids=frozenset(s.strip() for s in staff.split(",") if s.strip()),
            ruta_db=os.environ.get("BOT_DB", "").strip() or RUTA_DB,
            formato=os.environ.get("BOT_FORMATO", "si").strip().lower() not in ("no", "0", "false"),
            tarjetas=os.environ.get("BOT_TARJETAS", "si").strip().lower() not in ("no", "0", "false"),
            bienvenida_muro=os.environ.get("BOT_BIENVENIDA_MURO", "si").strip().lower()
            not in ("no", "0", "false"),
            despedida=os.environ.get("BOT_DESPEDIDA", "no").strip().lower() in ("si", "sí", "1", "true"),
            zona_horaria=_zona("BOT_ZONA_HORARIA", "America/Bogota"),
            ia_clave=os.environ.get("BOT_IA_CLAVE", "").strip(),
            ia_url=os.environ.get("BOT_IA_URL", "").strip() or "https://api.groq.com/openai/v1/chat/completions",
        )


def recuperar_db_mal_nombrada(ruta: str = RUTA_DB, erronea: str = RUTA_DB_ERRONEA) -> str | None:
    """Si existe la base con el nombre equivocado, es la que se ha usado últimamente: pasa a ser
    la buena. La de antes no se borra, se guarda al lado. Devuelve qué hizo, o None si nada."""
    if not os.path.exists(erronea):
        return None
    guardada = None
    if os.path.exists(ruta):
        base = ruta.removesuffix(".db") + "-hasta-29-11"
        guardada, n = base + ".db", 2
        while os.path.exists(guardada):
            guardada, n = f"{base}-{n}.db", n + 1
        os.replace(ruta, guardada)
    for extra in ("", "-journal"):
        if os.path.exists(erronea + extra):
            os.replace(erronea + extra, ruta + extra)
    aviso = f"La base de datos {erronea} ahora se llama {ruta}"
    return aviso + (f"; la anterior se guardó como {guardada}" if guardada else "")
