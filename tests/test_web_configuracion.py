import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from consultorio.datos import conexion
from consultorio.web import crear_app


class ConfiguracionProduccionTest(unittest.TestCase):
    """Valida el arranque de la app según el entorno declarado."""

    def setUp(self):
        self._directorio = tempfile.TemporaryDirectory()
        self._db_original = conexion.DB_PATH
        conexion.DB_PATH = Path(self._directorio.name) / "prueba.db"

    def tearDown(self):
        conexion.DB_PATH = self._db_original
        self._directorio.cleanup()

    def test_produccion_sin_public_base_url_falla(self):
        with patch.dict(
            os.environ,
            {"ENVIRONMENT": "production", "PUBLIC_BASE_URL": ""},
        ):
            with self.assertRaises(RuntimeError):
                crear_app({"SECRET_KEY": "clave-de-prueba"})

    def test_produccion_con_public_base_url_arranca(self):
        with patch.dict(
            os.environ,
            {
                "ENVIRONMENT": "production",
                "PUBLIC_BASE_URL": "https://consultorio.pe",
            },
        ):
            app = crear_app({"SECRET_KEY": "clave-de-prueba"})

        self.assertFalse(app.config["TESTING"])
        self.assertTrue(Path(conexion.DB_PATH).exists())

    def test_modo_pruebas_no_exige_public_base_url(self):
        with patch.dict(
            os.environ,
            {"ENVIRONMENT": "production", "PUBLIC_BASE_URL": ""},
        ):
            app = crear_app(
                {"TESTING": True, "SECRET_KEY": "clave-de-prueba"}
            )

        self.assertTrue(app.config["TESTING"])

    def test_desarrollo_no_exige_public_base_url(self):
        with patch.dict(
            os.environ, {"ENVIRONMENT": "", "PUBLIC_BASE_URL": ""}
        ):
            app = crear_app(
                {"TESTING": False, "SECRET_KEY": "clave-de-prueba"}
            )

        self.assertFalse(app.config["TESTING"])


if __name__ == "__main__":
    unittest.main()
