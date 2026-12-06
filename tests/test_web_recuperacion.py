import os
import re
import unittest
from unittest.mock import patch

from base_web import (
    DNI_RECEPCIONISTA,
    PASSWORD_PACIENTE,
    BaseWebTest,
)

from consultorio.autenticacion.recuperacion import MENSAJE_GENERICO
from consultorio.web.auth import _base_url

DNI_PACIENTE = "11111111"
EMAIL_PACIENTE = "ana@example.com"
EMAIL_RECEPCIONISTA = "recepcion@consultorio.pe"


class RecuperacionWebTest(BaseWebTest):
    def setUp(self):
        super().setUp()
        self.paciente = self.crear_paciente()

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

    # ---------- Utilidades ----------

    def _solicitar(self, dni=DNI_PACIENTE, email=EMAIL_PACIENTE):
        return self.client.post(
            "/recuperar",
            data={
                "dni": dni,
                "email": email,
                "csrf_token": self.token_csrf(),
            },
        )

    def _token_de(self, respuesta):
        html = respuesta.get_data(as_text=True)
        coincidencia = re.search(r"/recuperar/([A-Za-z0-9_\-]+)", html)
        self.assertIsNotNone(coincidencia, html)
        return coincidencia.group(1)

    def _restablecer(self, token, password, confirmacion=None):
        return self.client.post(
            f"/recuperar/{token}",
            data={
                "password": password,
                "confirmacion": confirmacion or password,
                "csrf_token": self.token_csrf(),
            },
        )

    # ---------- Solicitud ----------

    def test_get_recuperar_se_renderiza(self):
        respuesta = self.client.get("/recuperar")

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn(
            "Recupera tu contraseña", respuesta.get_data(as_text=True)
        )

    def test_get_recuperar_muestra_el_ttl_configurado(self):
        with patch.dict(os.environ, {"RECUPERACION_TTL_MINUTOS": "5"}):
            respuesta = self.client.get("/recuperar")

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("5 minutos", respuesta.get_data(as_text=True))

    def test_post_sin_csrf_rechaza(self):
        respuesta = self.client.post(
            "/recuperar",
            data={"dni": DNI_PACIENTE, "email": EMAIL_PACIENTE},
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn(
            "token de seguridad", respuesta.get_data(as_text=True).lower()
        )

    def test_solicitud_valida_muestra_mensaje_y_enlace_demo(self):
        respuesta = self._solicitar()
        html = respuesta.get_data(as_text=True)

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn(MENSAJE_GENERICO, html)
        self.assertIn("Modo demo", html)
        self.assertIn("/recuperar/", html)

    def test_solicitud_inexistente_misma_respuesta_sin_enlace(self):
        respuesta = self._solicitar(dni="99999999")
        html = respuesta.get_data(as_text=True)

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn(MENSAJE_GENERICO, html)
        self.assertNotIn("Modo demo", html)
        self.assertNotIn("/recuperar/", html)

    def test_public_base_url_tiene_prioridad_sobre_el_host(self):
        with patch.dict(
            os.environ, {"PUBLIC_BASE_URL": "https://consultorio.pe/"}
        ):
            with self.app.test_request_context(
                "/recuperar", base_url="https://sitio-no-confiable.example"
            ):
                self.assertEqual(_base_url(), "https://consultorio.pe")

    def test_host_publico_sin_public_base_url_falla(self):
        with patch.dict(os.environ, {"PUBLIC_BASE_URL": ""}):
            with self.app.test_request_context(
                "/recuperar", base_url="https://sitio-no-confiable.example"
            ):
                with self.assertRaises(RuntimeError):
                    _base_url()

    def test_host_local_sin_public_base_url_usa_url_root(self):
        with patch.dict(os.environ, {"PUBLIC_BASE_URL": ""}):
            with self.app.test_request_context(
                "/recuperar", base_url="http://127.0.0.1:5000"
            ):
                self.assertEqual(_base_url(), "http://127.0.0.1:5000")

    def test_solicitud_sin_url_publica_responde_error_controlado(self):
        with patch(
            "consultorio.web.auth._base_url",
            side_effect=RuntimeError("sin URL pública"),
        ):
            respuesta = self._solicitar()

        html = respuesta.get_data(as_text=True)
        self.assertEqual(respuesta.status_code, 503)
        self.assertIn("Contacta a recepción", html)
        self.assertNotIn("/recuperar/", html)

    def test_usuario_logueado_es_redirigido_de_recuperar(self):
        self.iniciar_sesion(DNI_PACIENTE, PASSWORD_PACIENTE)

        respuesta = self.client.get("/recuperar")

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/paciente", respuesta.headers["Location"])

    # ---------- Enlace ----------

    def test_enlace_valido_muestra_formulario(self):
        token = self._token_de(self._solicitar())

        respuesta = self.client.get(f"/recuperar/{token}")
        html = respuesta.get_data(as_text=True)

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("Define tu nueva contraseña", html)
        self.assertIn("Ana Pérez", html)

    def test_enlace_invalido_muestra_aviso(self):
        respuesta = self.client.get("/recuperar/token-inexistente")

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("no es válido", respuesta.get_data(as_text=True))

    # ---------- Reseteo ----------

    def test_restablecer_cambia_password_y_redirige(self):
        token = self._token_de(self._solicitar())

        respuesta = self._restablecer(token, "nueva-clave-123")

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/login?recuperado=1", respuesta.headers["Location"])

        login = self.iniciar_sesion(DNI_PACIENTE, "nueva-clave-123")
        self.assertEqual(login.status_code, 302)
        self.assertIn("/paciente", login.headers["Location"])

    def test_password_vieja_ya_no_sirve(self):
        token = self._token_de(self._solicitar())
        self._restablecer(token, "nueva-clave-123")

        respuesta = self.iniciar_sesion(DNI_PACIENTE, PASSWORD_PACIENTE)

        self.assertEqual(respuesta.status_code, 401)

    def test_password_distinta_rechazada_y_token_sigue_vivo(self):
        token = self._token_de(self._solicitar())

        respuesta = self._restablecer(
            token, "nueva-clave-123", "otra-clave-123"
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("no coinciden", respuesta.get_data(as_text=True))
        self.assertEqual(
            self._restablecer(token, "nueva-clave-123").status_code, 302
        )

    def test_password_corta_rechazada(self):
        token = self._token_de(self._solicitar())

        respuesta = self._restablecer(token, "corta")

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("al menos 8", respuesta.get_data(as_text=True))

    def test_token_un_solo_uso_en_web(self):
        token = self._token_de(self._solicitar())
        self.assertEqual(
            self._restablecer(token, "nueva-clave-123").status_code, 302
        )

        segunda = self._restablecer(token, "otra-clave-123")

        self.assertEqual(segunda.status_code, 400)
        self.assertIn("no es válido", segunda.get_data(as_text=True))

    def test_login_muestra_aviso_de_password_actualizada(self):
        respuesta = self.client.get("/login?recuperado=1")

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn(
            "Tu contraseña se actualizó", respuesta.get_data(as_text=True)
        )

    def test_login_sin_parametro_no_muestra_el_aviso(self):
        respuesta = self.client.get("/login")

        self.assertNotIn(
            "Tu contraseña se actualizó", respuesta.get_data(as_text=True)
        )

    def test_redireccion_tras_reset_muestra_el_aviso(self):
        token = self._token_de(self._solicitar())

        respuesta = self._restablecer(token, "nueva-clave-123")
        seguimiento = self.client.get(respuesta.headers["Location"])

        self.assertIn(
            "Tu contraseña se actualizó",
            seguimiento.get_data(as_text=True),
        )

    def test_sesion_local_se_limpia_al_restablecer(self):
        token = self._token_de(self._solicitar())
        self.iniciar_sesion(DNI_PACIENTE, PASSWORD_PACIENTE)
        self.assertIsNotNone(self.sesion_usuario())

        respuesta = self._restablecer(token, "nueva-clave-123")

        self.assertEqual(respuesta.status_code, 302)
        self.assertIsNone(self.sesion_usuario())

    def test_recepcionista_puede_restablecer(self):
        token = self._token_de(
            self._solicitar(
                dni=DNI_RECEPCIONISTA, email=EMAIL_RECEPCIONISTA
            )
        )

        respuesta = self._restablecer(token, "nueva-recepcion-123")

        self.assertEqual(respuesta.status_code, 302)
        login = self.iniciar_sesion(
            DNI_RECEPCIONISTA, "nueva-recepcion-123"
        )
        self.assertEqual(login.status_code, 302)
        self.assertIn("/recepcion", login.headers["Location"])


if __name__ == "__main__":
    unittest.main()
