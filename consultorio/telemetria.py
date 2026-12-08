"""Telemetría opcional con Azure Monitor para la web.

El contenedor Linux personalizado de App Service no recibe instrumentación
automática, así que la app configura el distro de OpenTelemetry al arrancar.
Sin `APPLICATIONINSIGHTS_CONNECTION_STRING` no se importa el SDK y la app
funciona igual (local, pruebas y demo sin Azure).
"""

import logging
import os

NOMBRE_LOGGER = "consultorio"


def _cargar_configurador():
    """Importa el SDK solo cuando hace falta (arranque más rápido)."""
    from azure.monitor.opentelemetry import configure_azure_monitor

    return configure_azure_monitor


def configurar_telemetria():
    """Activa Azure Monitor si hay cadena de conexión. Devuelve si lo hizo."""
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
    )
    logging.getLogger(NOMBRE_LOGGER).setLevel(logging.INFO)
    return True
