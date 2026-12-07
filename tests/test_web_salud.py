from unittest.mock import patch

from base_web import BaseWebTest


class SaludTest(BaseWebTest):
    def test_health_responde_ok_sin_login(self):
        respuesta = self.client.get("/health")

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.get_json(), {"status": "ok"})

    def test_health_devuelve_503_si_falla_la_base(self):
        with patch(
            "consultorio.web.obtener_conexion",
            side_effect=RuntimeError("base no disponible"),
        ):
            respuesta = self.client.get("/health")

        self.assertEqual(respuesta.status_code, 503)
        self.assertEqual(respuesta.get_json(), {"status": "error"})

    def test_health_no_revela_detalles_del_error(self):
        with patch(
            "consultorio.web.obtener_conexion",
            side_effect=RuntimeError("ruta-secreta.db"),
        ):
            respuesta = self.client.get("/health")

        self.assertNotIn("ruta-secreta", respuesta.get_data(as_text=True))
