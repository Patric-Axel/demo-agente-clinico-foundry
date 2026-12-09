"""Telemetría opcional con Azure Monitor para la web.

El contenedor Linux personalizado de App Service no recibe instrumentación
automática, así que la app configura el distro de OpenTelemetry al arrancar.
Sin `APPLICATIONINSIGHTS_CONNECTION_STRING` no se importa el SDK y la app
funciona igual (local, pruebas y demo sin Azure).
"""

import logging
import os

NOMBRE_LOGGER = "consultorio"

# Se activa solo cuando hay cadena de conexión y el SDK quedó configurado.
_ACTIVA = False


def _cargar_configurador():
    """Importa el SDK solo cuando hace falta (arranque más rápido)."""
    from azure.monitor.opentelemetry import configure_azure_monitor

    return configure_azure_monitor


def _instrumentar_flask():
    """Instrumenta Flask aunque el distro omita el auto-instrumentado.

    El distro carga los instrumentadores por entry points y, si detecta un
    conflicto de dependencias, se salta Flask en silencio. Aquí se fuerza la
    instrumentación con `skip_dep_check`; es idempotente.
    """
    from opentelemetry.instrumentation.flask import FlaskInstrumentor

    FlaskInstrumentor().instrument(skip_dep_check=True)


def esta_activa():
    """Indica si la telemetría quedó configurada en este proceso."""
    return _ACTIVA


def configurar_telemetria():
    """Activa Azure Monitor si hay cadena de conexión. Devuelve si lo hizo."""
    global _ACTIVA

    cadena = os.environ.get(
        "APPLICATIONINSIGHTS_CONNECTION_STRING", ""
    ).strip()
    if not cadena:
        return False

    try:
        configurador = _cargar_configurador()
    except ImportError:
        logging.getLogger(NOMBRE_LOGGER).warning(
            "azure-monitor-opentelemetry no está instalado; "
            "la app arranca sin telemetría."
        )
        return False

    configurador(
        connection_string=cadena,
        logger_name=NOMBRE_LOGGER,
        instrumentation_options={"flask": {"enabled": True}},
    )
    try:
        _instrumentar_flask()
    except Exception:  # noqa: BLE001 - la telemetría nunca debe tumbar la app
        logging.getLogger(NOMBRE_LOGGER).warning(
            "No se pudo instrumentar Flask; la app sigue funcionando.",
            exc_info=True,
        )

    logging.getLogger(NOMBRE_LOGGER).setLevel(logging.INFO)
    _ACTIVA = True
    return True
