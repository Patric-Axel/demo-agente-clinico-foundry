import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from consultorio import telemetria
from consultorio.datos import conexion
from consultorio.web import crear_app

VARIABLE = "APPLICATIONINSIGHTS_CONNECTION_STRING"
INSTRUMENTADOR = "opentelemetry.instrumentation.flask.FlaskInstrumentor"


class TelemetriaTest(unittest.TestCase):
    def setUp(self):
        self._previo = os.environ.pop(VARIABLE, None)
        telemetria._ACTIVA = False

    def tearDown(self):
        os.environ.pop(VARIABLE, None)
        if self._previo is not None:
            os.environ[VARIABLE] = self._previo
        telemetria._ACTIVA = False

    def test_sin_cadena_de_conexion_no_hace_nada(self):
        with (
            patch.object(telemetria, "_cargar_configurador") as cargador,
            patch.object(telemetria, "_instrumentar_flask") as instrumentar,
        ):
            self.assertFalse(telemetria.configurar_telemetria())

        cargador.assert_not_called()
        instrumentar.assert_not_called()
        self.assertFalse(telemetria.esta_activa())

    def test_con_cadena_configura_azure_monitor(self):
        os.environ[VARIABLE] = "InstrumentationKey=0000"

        with (
            patch.object(telemetria, "_cargar_configurador") as cargador,
            patch.object(telemetria, "_instrumentar_flask") as instrumentar,
        ):
            self.assertTrue(telemetria.configurar_telemetria())

        argumentos = cargador.return_value.call_args.kwargs
        self.assertEqual(
            argumentos["connection_string"], "InstrumentationKey=0000"
        )
        self.assertEqual(argumentos["logger_name"], "consultorio")
        self.assertEqual(
            argumentos["instrumentation_options"],
            {"flask": {"enabled": True}},
        )
        instrumentar.assert_called_once()
        self.assertTrue(telemetria.esta_activa())

    def test_sin_sdk_instalado_la_app_arranca_igual(self):
        os.environ[VARIABLE] = "InstrumentationKey=0000"

        with (
            patch.object(
                telemetria,
                "_cargar_configurador",
                side_effect=ImportError("sin sdk"),
            ),
            patch.object(telemetria, "_instrumentar_flask") as instrumentar,
        ):
            self.assertFalse(telemetria.configurar_telemetria())

        instrumentar.assert_not_called()
        self.assertFalse(telemetria.esta_activa())

    def test_si_falla_la_instrumentacion_no_tumba_el_arranque(self):
        os.environ[VARIABLE] = "InstrumentationKey=0000"

        with (
            patch.object(telemetria, "_cargar_configurador"),
            patch.object(
                telemetria,
                "_instrumentar_flask",
                side_effect=RuntimeError("boom"),
            ),
        ):
            self.assertTrue(telemetria.configurar_telemetria())

        self.assertTrue(telemetria.esta_activa())

    def test_una_cadena_en_blanco_se_ignora(self):
        os.environ[VARIABLE] = "   "

        with patch.object(telemetria, "_cargar_configurador") as cargador:
            self.assertFalse(telemetria.configurar_telemetria())

        cargador.assert_not_called()
        self.assertFalse(telemetria.esta_activa())


class InstrumentarAppTest(unittest.TestCase):
    """Cubre la instrumentación de la instancia concreta de Flask."""

    def setUp(self):
        telemetria._ACTIVA = False

    def tearDown(self):
        telemetria._ACTIVA = False

    def test_sin_telemetria_no_instrumenta_nada(self):
        with patch(INSTRUMENTADOR) as instrumentador:
            self.assertFalse(telemetria.instrumentar_app(object()))

        instrumentador.assert_not_called()

    def test_instrumenta_la_instancia_recibida(self):
        telemetria._ACTIVA = True
        app = object()

        with patch(INSTRUMENTADOR) as instrumentador:
            self.assertTrue(telemetria.instrumentar_app(app))

        instrumentador.return_value.instrument_app.assert_called_once_with(
            app
        )

    def test_si_falla_no_interrumpe_el_arranque(self):
        telemetria._ACTIVA = True

        with patch(INSTRUMENTADOR) as instrumentador:
            instrumentador.return_value.instrument_app.side_effect = (
                RuntimeError("boom")
            )
            self.assertFalse(telemetria.instrumentar_app(object()))

    def test_fuerza_la_clase_si_el_distro_no_lo_hizo(self):
        with patch(INSTRUMENTADOR) as instrumentador:
            instrumentador.return_value._is_instrumented_by_opentelemetry = (
                False
            )
            telemetria._instrumentar_flask()

        instrumentador.return_value.instrument.assert_called_once_with(
            skip_dep_check=True
        )

    def test_no_reinstrumenta_la_clase_si_ya_estaba(self):
        with patch(INSTRUMENTADOR) as instrumentador:
            instrumentador.return_value._is_instrumented_by_opentelemetry = (
                True
            )
            telemetria._instrumentar_flask()

        instrumentador.return_value.instrument.assert_not_called()


class CrearAppTelemetriaTest(unittest.TestCase):
    """La app real se instrumenta después de crearse, no antes."""

    def setUp(self):
        telemetria._ACTIVA = False
        self._directorio = tempfile.TemporaryDirectory()
        self._db_original = conexion.DB_PATH
        conexion.DB_PATH = Path(self._directorio.name) / "prueba.db"

    def tearDown(self):
        conexion.DB_PATH = self._db_original
        self._directorio.cleanup()
        telemetria._ACTIVA = False

    def test_crear_app_instrumenta_su_instancia(self):
        with patch.object(telemetria, "instrumentar_app") as instrumentar:
            app = crear_app({"TESTING": True, "SECRET_KEY": "clave"})

        instrumentar.assert_called_once_with(app)
        self.assertTrue(hasattr(app, "wsgi_app"))


class SpanServidorTest(unittest.TestCase):
    """Prueba real: una petición deja un span de servidor exportable.

    Es el span que Azure Monitor convierte en la tabla `requests`. Se usa un
    exportador en memoria para no enviar nada a Azure.
    """

    @classmethod
    def setUpClass(cls):
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
            InMemorySpanExporter,
        )

        cls._exportador = InMemorySpanExporter()
        proveedor = TracerProvider()
        proveedor.add_span_processor(
            SimpleSpanProcessor(cls._exportador)
        )
        trace.set_tracer_provider(proveedor)
    def setUp(self):
        self._exportador.clear()

        telemetria._ACTIVA = False
        self._directorio = tempfile.TemporaryDirectory()
        self._db_original = conexion.DB_PATH
        conexion.DB_PATH = Path(self._directorio.name) / "prueba.db"

    def tearDown(self):
        conexion.DB_PATH = self._db_original
        self._directorio.cleanup()
        telemetria._ACTIVA = False

    def test_una_peticion_genera_un_span_de_servidor(self):
        from opentelemetry.trace import SpanKind

        telemetria._ACTIVA = True
        app = crear_app({"TESTING": True, "SECRET_KEY": "clave"})
        self._exportador.clear()

        app.test_client().get("/health")

        servidor = [
            span
            for span in self._exportador.get_finished_spans()
            if span.kind is SpanKind.SERVER
        ]
        self.assertEqual(len(servidor), 1)
        self.assertIn("/health", servidor[0].name)


if __name__ == "__main__":
    unittest.main()
