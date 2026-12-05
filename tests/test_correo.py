import io
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from consultorio.notificaciones import correo


class CorreoTest(unittest.TestCase):
    def test_sin_smtp_se_usa_modo_demo(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SMTP_HOST", None)
            self.assertFalse(correo.correo_configurado())
            self.assertTrue(correo.modo_demo())

    def test_con_smtp_se_desactiva_el_modo_demo(self):
        with patch.dict(os.environ, {"SMTP_HOST": "smtp.example.com"}):
            self.assertTrue(correo.correo_configurado())
            self.assertFalse(correo.modo_demo())

    def test_mostrar_enlace_por_defecto_en_demo(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SMTP_HOST", None)
            os.environ.pop("RECUPERACION_MOSTRAR_ENLACE", None)
            self.assertTrue(correo.mostrar_enlace_demo())

    def test_mostrar_enlace_se_puede_desactivar(self):
        with patch.dict(
            os.environ, {"RECUPERACION_MOSTRAR_ENLACE": "0"}
        ):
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
            os.environ.pop("SMTP_HOST", None)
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


if __name__ == "__main__":
    unittest.main()
