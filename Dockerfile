#Bigotes en un contenedor: para montarlo en un VPS o en casa con un solo comando
#(docker compose up -d). Lee la cuenta del .env y guarda la base de datos en /app/datos.
FROM python:3.15-slim

#git, para instalar zarpabot desde GitHub (aún no está en PyPI)
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

#primero solo las dependencias: si no cambian, Docker reutiliza esta capa y construye en segundos
COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py pyproject.toml CHANGELOG.md ./
COPY bot ./bot

#sin permisos de administrador dentro del contenedor
RUN useradd --create-home bigotes && mkdir -p datos && chown bigotes:bigotes datos
USER bigotes

#la base de datos y sus copias, fuera del contenedor para no perderlas al actualizar
VOLUME ["/app/datos"]

#que los mensajes de la consola salgan al momento en docker logs
ENV PYTHONUNBUFFERED=1
CMD ["python", "main.py"]
