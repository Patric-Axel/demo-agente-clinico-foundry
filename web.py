import os

from consultorio.web import crear_app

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
