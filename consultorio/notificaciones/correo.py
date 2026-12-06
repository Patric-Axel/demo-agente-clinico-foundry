"""Envío de correo para la recuperación de contraseñas.

La implementación usa SMTP para desarrollo y para servidores con salida de
correo permitida. En Azure App Service conviene sustituir el envío por un
proveedor con API (muy probablemente Azure Communication Services Email);
el punto de integración es :func:`enviar_correo`.

TODO: integrar Azure Communication Services Email cuando se despliegue en
Azure, manteniendo el modo demo para pruebas locales.
"""

import os
import smtplib
from email.message import EmailMessage

TIEMPO_ESPERA_SMTP = 10
VALORES_VERDADEROS = ("1", "true", "si", "sí")


def _texto_env(nombre, defecto=""):
    return (os.getenv(nombre) or defecto).strip()


def _entero_env(nombre, defecto):
    try:
        return int(_texto_env(nombre, str(defecto)))
    except ValueError:
        return defecto


def correo_configurado():
    """Indica si hay un servidor SMTP configurado."""
    return bool(_texto_env("SMTP_HOST"))


def modo_demo():
    """Sin SMTP configurado, el correo se muestra en consola."""
    return not correo_configurado()


def mostrar_enlace_demo():
    """El enlace solo se muestra cuando no hay SMTP configurado."""
    if not modo_demo():
        return False
    valor = os.getenv("RECUPERACION_MOSTRAR_ENLACE")
    if valor is None:
        return True
    return valor.strip().lower() in VALORES_VERDADEROS


def construir_enlace(base_url, token):
    """Construye el enlace público de restablecimiento."""
    return f"{base_url.rstrip('/')}/recuperar/{token}"


def mensaje_recuperacion(nombre, enlace, minutos):
    """Devuelve (asunto, texto) del correo de recuperación."""
    nombre = (nombre or "").strip() or "paciente"
    asunto = "Recupera tu contraseña · Alicia"
    texto = (
        f"Hola, {nombre}:\n\n"
        "Recibimos una solicitud para restablecer la contraseña de tu "
        "cuenta en Alicia, el consultorio psicológico.\n\n"
        "Abre este enlace para crear una nueva contraseña "
        f"(válido por {minutos} minutos y de un solo uso):\n\n"
        f"{enlace}\n\n"
        "Si no solicitaste este cambio, puedes ignorar este correo: tu "
        "contraseña actual seguirá funcionando.\n\n"
        "— Equipo de Alicia"
    )
    return asunto, texto


def _enviar_smtp(destinatario, asunto, texto):
    host = _texto_env("SMTP_HOST")
    puerto = _entero_env("SMTP_PORT", 587)
    usuario = _texto_env("SMTP_USER")
    clave = os.getenv("SMTP_PASSWORD") or ""
    remitente = _texto_env("SMTP_FROM", usuario or "no-reply@localhost")
    usar_ssl = _texto_env("SMTP_SSL", "0").lower() in VALORES_VERDADEROS
    usar_starttls = (
        _texto_env("SMTP_STARTTLS", "1").lower() in VALORES_VERDADEROS
    )

    mensaje = EmailMessage()
    mensaje["From"] = remitente
    mensaje["To"] = destinatario
    mensaje["Subject"] = asunto
    mensaje.set_content(texto)

    if usar_ssl:
        with smtplib.SMTP_SSL(
            host, puerto, timeout=TIEMPO_ESPERA_SMTP
        ) as servidor:
            if usuario:
                servidor.login(usuario, clave)
            servidor.send_message(mensaje)
    else:
        with smtplib.SMTP(
            host, puerto, timeout=TIEMPO_ESPERA_SMTP
        ) as servidor:
            if usar_starttls:
                servidor.starttls()
            if usuario:
                servidor.login(usuario, clave)
            servidor.send_message(mensaje)


def enviar_correo(destinatario, asunto, texto):
    """Envía un correo o lo imprime en modo demo.

    Devuelve ``True`` si el mensaje se entregó al SMTP o se mostró en
    consola; ``False`` si faltó el destinatario o falló el envío.
    """
    destinatario = (destinatario or "").strip()
    if not destinatario:
        return False

    if modo_demo():
        print("\n--- Correo (modo demo, no se envió) ---")
        print(f"Para: {destinatario}")
        print(f"Asunto: {asunto}")
        print(texto)
        print("--- Fin del correo ---\n")
        return True

    try:
        _enviar_smtp(destinatario, asunto, texto)
        return True
    except (OSError, smtplib.SMTPException) as error:
        print(f"Advertencia: no se pudo enviar el correo: {error}")
        return False
