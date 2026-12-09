# Imagen del consultorio para Azure App Service (Linux) y ACR.
# El contenedor escucha en 8000 porque App Service enruta ese puerto con
# WEBSITES_PORT=8000.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000 \
    TZ=America/Lima

RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements.txt

COPY . .

# La base SQLite vive en /home/data (almacenamiento persistente de App
# Service). El contenedor se ejecuta como root porque App Service monta
# /home con propietario root; el sandbox de App Service ya aísla la app.
RUN mkdir -p /home/data

EXPOSE 8000

# Un solo worker: el límite de intentos de login y el journal de SQLite
# viven en el proceso. Los hilos cubren la concurrencia del demo.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", "--timeout", "120", "web:app"]
