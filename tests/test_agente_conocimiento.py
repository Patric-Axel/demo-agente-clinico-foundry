import os
import unittest
from unittest.mock import patch

from consultorio.agente import conocimiento
from consultorio.agente.tools import TOOLS, crear_funciones

ENTORNO = {
    "AZURE_SEARCH_ENDPOINT": "https://ejemplo.search.windows.net",
    "AZURE_SEARCH_INDEX": "documentos",
    "AZURE_SEARCH_KEY": "clave-de-consulta",
}

VARIABLES = (
    "AZURE_SEARCH_ENDPOINT",
    "AZURE_SEARCH_INDEX",
    "AZURE_SEARCH_KEY",
    "AZURE_SEARCH_FILTER",
)


class ClienteFalso:
    def __init__(self, filas=None, error=None):
        self.filas = filas or []
        self.error = error
        self.llamadas = []

    def search(self, **parametros):
        self.llamadas.append(parametros)
        if self.error:
            raise self.error
        return self.filas


class ConocimientoTest(unittest.TestCase):
    def setUp(self):
        self._entorno = patch.dict(os.environ, {}, clear=False)
        self._entorno.start()
        for variable in VARIABLES:
            os.environ.pop(variable, None)

    def tearDown(self):
        self._entorno.stop()

    def _buscar(self, consulta, cliente, entorno=None):
        with patch.dict(os.environ, entorno or ENTORNO):
            with patch.object(
                conocimiento, "_crear_cliente", return_value=cliente
            ):
                return conocimiento.buscar_conocimiento(consulta)

    def test_sin_configuracion_devuelve_error_controlado(self):
        resultado = conocimiento.buscar_conocimiento("cancelaciones")

        self.assertFalse(resultado["success"])
        self.assertIn("no está configurada", resultado["mensaje"])

    def test_consulta_vacia_se_rechaza(self):
        resultado = self._buscar("   ", ClienteFalso())

        self.assertFalse(resultado["success"])
        self.assertIn("Falta el texto", resultado["mensaje"])

    def test_devuelve_fragmentos_normalizados(self):
        cliente = ClienteFalso([
            {
                "titulo": "Política de cancelación",
                "fragmento": "Cancela con 24 horas de anticipación.",
                "fuente": "politicas.pdf",
                "tipo": "politica",
            },
            {
                "titulo": "Perfil de la doctora Ruiz",
                "fragmento": "Psicóloga clínica con 12 años de experiencia.",
                "fuente": "doctores.pdf",
                "tipo": "doctor",
            },
        ])

        resultado = self._buscar("  cancelar cita  ", cliente)

        self.assertTrue(resultado["success"])
        self.assertEqual(len(resultado["resultados"]), 2)
        self.assertEqual(
            resultado["resultados"][0]["titulo"], "Política de cancelación"
        )
        self.assertEqual(
            resultado["resultados"][0]["fuente"], "politicas.pdf"
        )
        self.assertEqual(resultado["resultados"][1]["tipo"], "doctor")

    def test_limita_resultados_y_aplica_filtro_publico(self):
        cliente = ClienteFalso([])

        self._buscar("horarios", cliente)

        parametros = cliente.llamadas[0]
        self.assertEqual(parametros["search_text"], "horarios")
        self.assertEqual(parametros["top"], conocimiento.RESULTADOS_MAXIMOS)
        self.assertEqual(parametros["filter"], "es_publico eq true")

    def test_filtro_vacio_desactiva_la_restriccion(self):
        cliente = ClienteFalso([])

        self._buscar(
            "horarios", cliente, {**ENTORNO, "AZURE_SEARCH_FILTER": ""}
        )

        self.assertIsNone(cliente.llamadas[0]["filter"])

    def test_descarta_documentos_sin_fragmento(self):
        cliente = ClienteFalso([
            {"titulo": "Vacío", "fragmento": "   "},
            {"titulo": "Útil", "fragmento": "Texto con contenido."},
        ])

        resultado = self._buscar("politicas", cliente)

        self.assertEqual(len(resultado["resultados"]), 1)
        self.assertEqual(resultado["resultados"][0]["titulo"], "Útil")

    def test_sin_resultados_no_es_un_error(self):
        resultado = self._buscar("inexistente", ClienteFalso([]))

        self.assertTrue(resultado["success"])
        self.assertEqual(resultado["resultados"], [])
        self.assertIn("No encontré", resultado["mensaje"])

    def test_error_del_sdk_no_expone_detalles(self):
        cliente = ClienteFalso(error=RuntimeError("clave-secreta-123"))

        resultado = self._buscar("politicas", cliente)

        self.assertFalse(resultado["success"])
        self.assertNotIn("clave-secreta", resultado["mensaje"])

    def test_sin_dependencia_instalada_no_rompe(self):
        with patch.dict(os.environ, ENTORNO):
            with patch.object(
                conocimiento,
                "_crear_cliente",
                side_effect=ImportError("sin sdk"),
            ):
                resultado = conocimiento.buscar_conocimiento("politicas")

        self.assertFalse(resultado["success"])
        self.assertNotIn("sin sdk", resultado["mensaje"])

    def test_la_tool_esta_registrada_y_no_acepta_paciente_id(self):
        definicion = next(
            tool for tool in TOOLS if tool["name"] == "buscar_conocimiento"
        )
        propiedades = definicion["parameters"]["properties"]

        self.assertIn("consulta", propiedades)
        self.assertNotIn("paciente_id", propiedades)
        self.assertNotIn("dni", propiedades)
        self.assertIn("buscar_conocimiento", crear_funciones(1))
