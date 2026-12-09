import os

from consultorio.telemetria import configurar_telemetria
from consultorio.web import crear_app

# Se ejecuta antes de crear la app para que el distro configure el
# proveedor de trazas, métricas y logs. La app de Flask se instrumenta
# después, sobre su propia instancia, en `crear_app()`.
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
