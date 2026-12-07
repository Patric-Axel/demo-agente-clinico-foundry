import io
import os
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from base_entorno import forzar_modo_demo

from consultorio.autenticacion.servicio import autenticar, registrar_usuario
from consultorio.datos import conexion
from consultorio.datos.esquema import inicializar_base_datos
from consultorio.interfaz import login

DNI = "11111111"
EMAIL = "ana@example.com"
PASSWORD = "secreto123"


class ConsolaRecuperacionTest(unittest.TestCase):
    def setUp(self):
        self._directorio = tempfile.TemporaryDirectory()
        conexion.DB_PATH = Path(self._directorio.name) / "prueba.db"
        forzar_modo_demo()
        inicializar_base_datos()

        resultado = registrar_usuario(
            DNI, "Ana Pérez", "111111111", EMAIL, PASSWORD
        )
        self.assertTrue(resultado["success"], resultado)

        self._entorno = patch.dict(
            os.environ, {"RECUPERACION_MOSTRAR_ENLACE": "1"}
        )
        self._entorno.start()
        self.addCleanup(self._entorno.stop)

        self._correo = patch(
            "consultorio.notificaciones.correo.enviar_correo",
            return_value=True,
        )
        self._correo.start()
        self.addCleanup(self._correo.stop)

    def tearDown(self):
        self._directorio.cleanup()

    # ---------- Utilidades ----------

    def _flujo(self, passwords):
        salida = io.StringIO()
        llamadas = []

        def entrada_falsa(prompt=""):
            llamadas.append(prompt)
            if len(llamadas) == 1:
                return DNI
            if len(llamadas) == 2:
                return EMAIL
            token = re.search(
                r"/recuperar/([A-Za-z0-9_\-]+)", salida.getvalue()
            )
            self.assertIsNotNone(token, salida.getvalue())
            return token.group(1)

        with patch("builtins.input", side_effect=entrada_falsa):
            with patch(
                "consultorio.interfaz.login.getpass",
                side_effect=passwords,
            ):
                with redirect_stdout(salida):
                    login.recuperar_password()

        return salida.getvalue()

    # ---------- Flujo ----------

    def test_flujo_completo_restablece_password(self):
        salida = self._flujo(["nueva-clave-123", "nueva-clave-123"])

        self.assertTrue(autenticar(DNI, "nueva-clave-123")["success"])
        self.assertFalse(autenticar(DNI, PASSWORD)["success"])
        self.assertIn("Modo demo", salida)
        self.assertIn("Contraseña actualizada", salida)

    def test_password_distinta_no_cambia(self):
        salida = self._flujo(["nueva-clave-123", "otra-clave-123"])

        self.assertIn("no coinciden", salida)
        self.assertTrue(autenticar(DNI, PASSWORD)["success"])

    def test_token_invalido_no_pide_password(self):
        salida = io.StringIO()

        with patch("builtins.input", side_effect=[DNI, EMAIL, "no-existe"]):
            with patch("consultorio.interfaz.login.getpass") as getpass:
                with redirect_stdout(salida):
                    login.recuperar_password()

        getpass.assert_not_called()
        self.assertIn("no es válido", salida.getvalue())

    def test_cancelar_sin_token_vuelve_al_menu(self):
        salida = io.StringIO()

        with patch("builtins.input", side_effect=[DNI, EMAIL, ""]):
            with patch("consultorio.interfaz.login.getpass") as getpass:
                with redirect_stdout(salida):
                    login.recuperar_password()

        getpass.assert_not_called()
        self.assertIn("Si el DNI y el correo coinciden", salida.getvalue())

    def test_menu_ofrece_recuperacion_y_sale(self):
        salida = io.StringIO()

        with patch(
            "consultorio.interfaz.login.recuperar_password"
        ) as recuperar:
            with patch("builtins.input", side_effect=["3", "4"]):
                with redirect_stdout(salida):
                    resultado = login.menu_sesion()

        recuperar.assert_called_once()
        self.assertIsNone(resultado)
        self.assertIn("Recuperar contraseña", salida.getvalue())


if __name__ == "__main__":
    unittest.main()
