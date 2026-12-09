import io
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from consultorio.notificaciones import correo

ENTORNO_ACS = {
    "ACS_CONNECTION_STRING": (
        "endpoint=https://ejemplo.communication.azure.com/;"
        "accesskey=clave-de-prueba"
    ),
    "ACS_SENDER": "DoNotReply@ejemplo.azurecomm.net",
}


class CorreoTest(unittest.TestCase):
    def _quitar_envio_real(self):
        for variable in (
            "SMTP_HOST",
            "ACS_CONNECTION_STRING",
            "ACS_SENDER",
        ):
            os.environ.pop(variable, None)

    def test_sin_smtp_se_usa_modo_demo(self):
        with patch.dict(os.environ, {}, clear=False):
            self._quitar_envio_real()
            self.assertFalse(correo.correo_configurado())
            self.assertTrue(correo.modo_demo())

    def test_con_smtp_se_desactiva_el_modo_demo(self):
        with patch.dict(os.environ, {"SMTP_HOST": "smtp.example.com"}):
            os.environ.pop("ACS_CONNECTION_STRING", None)
            os.environ.pop("ACS_SENDER", None)
            self.assertTrue(correo.correo_configurado())
            self.assertFalse(correo.modo_demo())

    def test_mostrar_enlace_por_defecto_en_demo(self):
        with patch.dict(os.environ, {}, clear=False):
            self._quitar_envio_real()
            os.environ.pop("RECUPERACION_MOSTRAR_ENLACE", None)
            self.assertTrue(correo.mostrar_enlace_demo())

    def test_mostrar_enlace_se_puede_desactivar(self):
        with patch.dict(
            os.environ, {"RECUPERACION_MOSTRAR_ENLACE": "0"}
        ):
            self._quitar_envio_real()
            self.assertFalse(correo.mostrar_enlace_demo())

    def test_con_smtp_no_se_muestra_el_enlace_aunque_se_fuerce(self):
        with patch.dict(
            os.environ,
            {
                "SMTP_HOST": "smtp.example.com",
                "RECUPERACION_MOSTRAR_ENLACE": "1",
            },
        ):
            self.assertFalse(correo.mostrar_enlace_demo())

    def test_construir_enlace_quita_barra_final(self):
        self.assertEqual(
            correo.construir_enlace("https://demo.example/", "abc123"),
            "https://demo.example/recuperar/abc123",
        )

    def test_mensaje_incluye_enlace_y_minutos(self):
        asunto, texto = correo.mensaje_recuperacion(
            "Ana", "https://demo.example/recuperar/abc123", 30
        )

        self.assertIn("Alicia", asunto)
        self.assertIn("Ana", texto)
        self.assertIn("https://demo.example/recuperar/abc123", texto)
        self.assertIn("30 minutos", texto)

    def test_enviar_correo_en_demo_imprime_y_devuelve_true(self):
        salida = io.StringIO()
        with patch.dict(os.environ, {}, clear=False):
            self._quitar_envio_real()
            with redirect_stdout(salida):
                enviado = correo.enviar_correo(
                    "ana@example.com", "Asunto", "Cuerpo del correo"
                )

        self.assertTrue(enviado)
        self.assertIn("modo demo", salida.getvalue())
        self.assertIn("ana@example.com", salida.getvalue())
        self.assertIn("Cuerpo del correo", salida.getvalue())

    def test_enviar_correo_sin_destinatario_devuelve_false(self):
        self.assertFalse(correo.enviar_correo("", "Asunto", "Cuerpo"))

    def test_enviar_correo_usa_smtp_configurado(self):
        entorno = {
            "SMTP_HOST": "smtp.example.com",
            "SMTP_PORT": "587",
            "SMTP_USER": "usuario",
            "SMTP_PASSWORD": "clave",
            "SMTP_FROM": "no-reply@example.com",
            "SMTP_STARTTLS": "1",
            "SMTP_SSL": "0",
        }

        with patch.dict(os.environ, entorno):
            os.environ.pop("ACS_CONNECTION_STRING", None)
            os.environ.pop("ACS_SENDER", None)
            with patch(
                "consultorio.notificaciones.correo.smtplib.SMTP"
            ) as smtp:
                servidor = smtp.return_value.__enter__.return_value
                enviado = correo.enviar_correo(
                    "ana@example.com", "Asunto", "Cuerpo"
                )

        self.assertTrue(enviado)
        smtp.assert_called_once()
        servidor.starttls.assert_called_once()
        servidor.login.assert_called_once_with("usuario", "clave")
        servidor.send_message.assert_called_once()

    # ---------- Azure Communication Services ----------

    def test_con_acs_se_desactiva_el_modo_demo(self):
        with patch.dict(os.environ, ENTORNO_ACS):
            os.environ.pop("SMTP_HOST", None)

            self.assertTrue(correo.acs_configurado())
            self.assertTrue(correo.correo_configurado())
            self.assertFalse(correo.modo_demo())
            self.assertFalse(correo.mostrar_enlace_demo())

    def test_enviar_correo_usa_acs(self):
        with patch.dict(os.environ, ENTORNO_ACS):
            os.environ.pop("SMTP_HOST", None)
            with patch(
                "consultorio.notificaciones.correo._enviar_acs"
            ) as acs:
                enviado = correo.enviar_correo(
                    "ana@example.com", "Asunto", "Cuerpo"
                )

        self.assertTrue(enviado)
        acs.assert_called_once_with(
            "ana@example.com", "Asunto", "Cuerpo"
        )

    def test_acs_con_valor_de_ejemplo_no_se_considera_configurado(self):
        ejemplo = {
            "ACS_CONNECTION_STRING": "TU_CONNECTION_STRING",
            "ACS_SENDER": "DoNotReply@TU_DOMINIO.azurecomm.net",
        }

        with patch.dict(os.environ, ejemplo):
            os.environ.pop("SMTP_HOST", None)

            self.assertFalse(correo.acs_configurado())
            self.assertTrue(correo.modo_demo())

    def test_acs_tiene_prioridad_sobre_smtp(self):
        entorno = {**ENTORNO_ACS, "SMTP_HOST": "smtp.example.com"}

        with patch.dict(os.environ, entorno):
            with patch(
                "consultorio.notificaciones.correo._enviar_acs"
            ) as acs:
                with patch(
                    "consultorio.notificaciones.correo._enviar_smtp"
                ) as smtp:
                    enviado = correo.enviar_correo(
                        "ana@example.com", "Asunto", "Cuerpo"
                    )

        self.assertTrue(enviado)
        acs.assert_called_once()
        smtp.assert_not_called()

    def test_fallo_de_acs_devuelve_false_sin_imprimir_el_correo(self):
        salida = io.StringIO()

        with patch.dict(os.environ, ENTORNO_ACS):
            os.environ.pop("SMTP_HOST", None)
            with patch(
                "consultorio.notificaciones.correo._enviar_acs",
                side_effect=RuntimeError("sin red"),
            ):
                with redirect_stdout(salida):
                    enviado = correo.enviar_correo(
                        "ana@example.com", "Asunto", "Cuerpo confidencial"
                    )

        self.assertFalse(enviado)
        self.assertNotIn("Cuerpo confidencial", salida.getvalue())


if __name__ == "__main__":
    unittest.main()
