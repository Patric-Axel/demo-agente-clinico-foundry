import os
import unittest
from unittest.mock import patch

from consultorio import telemetria

VARIABLE = "APPLICATIONINSIGHTS_CONNECTION_STRING"


class TelemetriaTest(unittest.TestCase):
    def setUp(self):
        self._previo = os.environ.pop(VARIABLE, None)

    def tearDown(self):
        os.environ.pop(VARIABLE, None)
        if self._previo is not None:
            os.environ[VARIABLE] = self._previo

    def test_sin_cadena_de_conexion_no_hace_nada(self):
        with patch.object(telemetria, "_cargar_configurador") as cargador:
            self.assertFalse(telemetria.configurar_telemetria())

        cargador.assert_not_called()

    def test_con_cadena_configura_azure_monitor(self):
        os.environ[VARIABLE] = "InstrumentationKey=0000"

        with patch.object(telemetria, "_cargar_configurador") as cargador:
            self.assertTrue(telemetria.configurar_telemetria())

        argumentos = cargador.return_value.call_args.kwargs
        self.assertEqual(
            argumentos["connection_string"], "InstrumentationKey=0000"
        )
        self.assertEqual(argumentos["logger_name"], "consultorio")

    def test_sin_sdk_instalado_la_app_arranca_igual(self):
        os.environ[VARIABLE] = "InstrumentationKey=0000"

        with patch.object(
            telemetria,
            "_cargar_configurador",
            side_effect=ImportError("sin sdk"),
        ):
            self.assertFalse(telemetria.configurar_telemetria())

    def test_una_cadena_en_blanco_se_ignora(self):
        os.environ[VARIABLE] = "   "

        with patch.object(telemetria, "_cargar_configurador") as cargador:
            self.assertFalse(telemetria.configurar_telemetria())

        cargador.assert_not_called()


if __name__ == "__main__":
    unittest.main()
