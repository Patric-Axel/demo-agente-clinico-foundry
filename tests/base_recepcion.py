import tempfile
import unittest
from pathlib import Path

from consultorio.autenticacion.servicio import registrar_usuario
from consultorio.datos import conexion
from consultorio.datos.esquema import inicializar_base_datos

DNI_RECEPCIONISTA = "70000001"
PASSWORD_RECEPCIONISTA = "recepcion123"
PASSWORD_PACIENTE = "secreto123"


class BaseRecepcionTest(unittest.TestCase):
    """Base con SQLite temporal para las pruebas del rol recepcionista."""

    def setUp(self):
        self._directorio = tempfile.TemporaryDirectory()
        conexion.DB_PATH = Path(self._directorio.name) / "prueba.db"
        inicializar_base_datos()

    def tearDown(self):
        self._directorio.cleanup()

    def _crear_paciente(
        self,
        dni="11111111",
        nombre="Paciente Uno",
        telefono="111111111",
        email="uno@example.com",
    ):
        resultado = registrar_usuario(
            dni, nombre, telefono, email, PASSWORD_PACIENTE
        )
        self.assertTrue(resultado["success"], resultado)
        return resultado["usuario"]
