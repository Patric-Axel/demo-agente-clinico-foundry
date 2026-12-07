import tempfile
import unittest
from pathlib import Path

from base_entorno import forzar_modo_demo

from consultorio.autenticacion.servicio import registrar_usuario
from consultorio.datos import conexion
from consultorio.seguridad import limite_intentos
from consultorio.web import crear_app

DNI_RECEPCIONISTA = "70000001"
PASSWORD_RECEPCIONISTA = "recepcion123"
PASSWORD_PACIENTE = "secreto123"


class BaseWebTest(unittest.TestCase):
    """Base con Flask, SQLite temporal y cliente de pruebas."""

    def setUp(self):
        limite_intentos.reiniciar()
        forzar_modo_demo()
        self._directorio = tempfile.TemporaryDirectory()
        conexion.DB_PATH = Path(self._directorio.name) / "prueba.db"
        self.app = crear_app({
            "TESTING": True,
            "SECRET_KEY": "clave-de-prueba",
            "CSRF_ENABLED": True,
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self._directorio.cleanup()

    # ---------- Utilidades ----------

    def crear_paciente(
        self,
        dni="11111111",
        nombre="Ana Pérez",
        telefono="111111111",
        email="ana@example.com",
        password=PASSWORD_PACIENTE,
    ):
        resultado = registrar_usuario(
            dni, nombre, telefono, email, password
        )
        self.assertTrue(resultado["success"], resultado)
        return resultado["usuario"]

    def token_csrf(self):
        with self.client.session_transaction() as sesion:
            token = sesion.get("_csrf_token")
            if not token:
                token = "token-de-prueba"
                sesion["_csrf_token"] = token
            return token

    def cabeceras(self):
        return {"X-CSRF-Token": self.token_csrf()}

    def iniciar_sesion(self, dni, password):
        token = self.token_csrf()
        respuesta = self.client.post(
            "/login",
            data={"dni": dni, "password": password, "csrf_token": token},
        )
        return respuesta

    def cerrar_sesion(self):
        return self.client.post(
            "/logout", headers=self.cabeceras()
        )

    def sesion_usuario(self):
        with self.client.session_transaction() as sesion:
            return sesion.get("usuario")
