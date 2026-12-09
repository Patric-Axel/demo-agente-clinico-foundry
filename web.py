import os

from consultorio.telemetria import configurar_telemetria
from consultorio.web import crear_app

# Debe ejecutarse antes de crear la app para que OpenTelemetry instrumente
# Flask, las peticiones salientes y el logging desde el primer request.
configurar_telemetria()

app = crear_app()


if __name__ == "__main__":
    puerto = int(os.getenv("PORT", "5000"))
    host = os.getenv("HOST", "127.0.0.1")
    depuracion = os.getenv("FLASK_DEBUG", "").strip().lower() in (
        "1",
        "true",
        "si",
        "sí",
    )

    print(f"Consultorio Psicológico · web disponible en http://{host}:{puerto}")
    app.run(host=host, port=puerto, debug=depuracion)
