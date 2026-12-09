import os

VARIABLES_DE_ENVIO_REAL = (
    "SMTP_HOST",
    "ACS_CONNECTION_STRING",
    "ACS_SENDER",
)


def forzar_modo_demo():
    """Quita la configuración de envío real del entorno de pruebas.

    Evita que un `.env` exportado en la shell (por ejemplo con ACS en modo
    demo) haga que las pruebas de recuperación dependan del entorno local.
    """
    for variable in VARIABLES_DE_ENVIO_REAL:
        os.environ.pop(variable, None)
