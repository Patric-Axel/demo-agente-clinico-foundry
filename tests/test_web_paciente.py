import unittest
from unittest.mock import patch

from base_web import PASSWORD_PACIENTE, BaseWebTest


class ChatPacienteWebTest(BaseWebTest):
    def setUp(self):
        super().setUp()
        self.paciente = self.crear_paciente()
        self.iniciar_sesion(self.paciente["dni"], PASSWORD_PACIENTE)

    def test_chat_se_renderiza_para_el_paciente(self):
        respuesta = self.client.get("/paciente")
        self.assertEqual(respuesta.status_code, 200)
        texto = respuesta.get_data(as_text=True)
        self.assertIn("Hola, Ana", texto)
        self.assertIn("Alicia", texto)

    def test_api_chat_devuelve_respuesta_y_guarda_hilo(self):
        with patch("consultorio.web.paciente.Conversacion") as conversacion:
            instancia = conversacion.return_value
            instancia.preguntar.return_value = "Claro, te ayudo con tu cita."
            instancia.ultima_respuesta_id = "resp-123"

            respuesta = self.client.post(
                "/api/chat",
                json={"mensaje": "Quiero una cita"},
                headers=self.cabeceras(),
            )

        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertTrue(datos["success"])
        self.assertEqual(
            datos["respuesta"], "Claro, te ayudo con tu cita."
        )

        with self.client.session_transaction() as sesion:
            self.assertEqual(
                sesion.get("conv_respuesta_id"), "resp-123"
            )

    def test_api_chat_reutiliza_el_hilo_previo(self):
        with self.client.session_transaction() as sesion:
            sesion["conv_respuesta_id"] = "resp-previo"

        with patch("consultorio.web.paciente.Conversacion") as conversacion:
            instancia = conversacion.return_value
            instancia.preguntar.return_value = "Seguimos."
            instancia.ultima_respuesta_id = "resp-nuevo"

            respuesta = self.client.post(
                "/api/chat",
                json={"mensaje": "Continúa"},
                headers=self.cabeceras(),
            )

        self.assertEqual(respuesta.status_code, 200)
        conversacion.assert_called_once_with("resp-previo")

    def test_api_chat_rechaza_mensaje_vacio(self):
        respuesta = self.client.post(
            "/api/chat",
            json={"mensaje": "   "},
            headers=self.cabeceras(),
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("Escribe un mensaje", respuesta.get_json()["mensaje"])

    def test_api_chat_informa_error_del_modelo(self):
        with patch("consultorio.web.paciente.Conversacion") as conversacion:
            conversacion.return_value.preguntar.side_effect = RuntimeError(
                "Faltan variables de entorno"
            )

            respuesta = self.client.post(
                "/api/chat",
                json={"mensaje": "Hola"},
                headers=self.cabeceras(),
            )

        self.assertEqual(respuesta.status_code, 502)
        datos = respuesta.get_json()
        self.assertFalse(datos["success"])
        self.assertIn("No pude conectar", datos["mensaje"])
        self.assertNotIn("Faltan variables", datos["mensaje"])
        self.assertNotIn("Detalle", datos["mensaje"])

    def test_api_reiniciar_limpia_el_hilo(self):
        with self.client.session_transaction() as sesion:
            sesion["conv_respuesta_id"] = "resp-123"

        respuesta = self.client.post(
            "/api/reiniciar", headers=self.cabeceras()
        )

        self.assertEqual(respuesta.status_code, 200)
        with self.client.session_transaction() as sesion:
            self.assertIsNone(sesion.get("conv_respuesta_id"))

    def test_api_chat_exige_csrf(self):
        respuesta = self.client.post(
            "/api/chat", json={"mensaje": "Hola"}
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(respuesta.get_json()["success"])

    def test_el_chat_incluye_el_catalogo_de_especialistas(self):
        respuesta = self.client.get("/paciente")

        self.assertEqual(respuesta.status_code, 200)
        texto = respuesta.get_data(as_text=True)
        self.assertIn("Especialistas", texto)
        self.assertIn('id="catalogo-lista"', texto)
        self.assertIn('id="filtro-especialidad"', texto)

    def test_api_doctores_pagina_de_seis(self):
        respuesta = self.client.get("/api/doctores")
        datos = respuesta.get_json()

        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(datos["success"])
        self.assertEqual(datos["por_pagina"], 6)
        self.assertEqual(datos["total"], 10)
        self.assertEqual(datos["paginas"], 2)
        self.assertEqual(len(datos["doctores"]), 6)
        self.assertTrue(datos["doctores"][0]["foto"])

    def test_api_doctores_filtra_por_especialidad_y_nombre(self):
        respuesta = self.client.get(
            "/api/doctores",
            query_string={"especialidad": "Psicología Clínica", "q": "ana"},
        )
        datos = respuesta.get_json()

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(datos["total"], 1)
        self.assertEqual(datos["doctores"][0]["nombre"], "Ana Torres")

    def test_api_doctores_requiere_sesion(self):
        self.cerrar_sesion()

        respuesta = self.client.get("/api/doctores")

        self.assertEqual(respuesta.status_code, 401)
        self.assertFalse(respuesta.get_json()["success"])

    def test_api_doctores_rechaza_a_la_recepcionista(self):
        self.cerrar_sesion()
        self.iniciar_sesion("70000001", "recepcion123")

        respuesta = self.client.get("/api/doctores")

        self.assertEqual(respuesta.status_code, 403)


if __name__ == "__main__":
    unittest.main()
