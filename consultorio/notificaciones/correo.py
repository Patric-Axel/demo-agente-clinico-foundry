"""Envío de correo para la recuperación de contraseñas.

El orden de prioridad es:

1. Azure Communication Services (ACS) si hay ``ACS_CONNECTION_STRING`` y
   ``ACS_SENDER``. Es la vía recomendada en App Service, donde el SMTP
   saliente suele estar bloqueado.
2. SMTP si hay ``SMTP_HOST`` (desarrollo o servidores con salida de correo).
3. Modo demo: sin ninguno de los dos, el mensaje se imprime en consola.
"""

import logging
import os
import smtplib
from email.message import EmailMessage

_registro = logging.getLogger(__name__)

TIEMPO_ESPERA_SMTP = 10
VALORES_VERDADEROS = ("1", "true", "si", "sí")


def _texto_env(nombre, defecto=""):
    return (os.getenv(nombre) or defecto).strip()


def _entero_env(nombre, defecto):
    try:
        return int(_texto_env(nombre, str(defecto)))
    except ValueError:
        return defecto


def acs_configurado():
    """Indica si Azure Communication Services está configurado.

    Se exige una cadena de conexión con ``endpoint`` y ``accesskey`` para no
    confundir un valor de ejemplo (``TU_CONNECTION_STRING``) con una cuenta
    real.
    """
    cadena = _texto_env("ACS_CONNECTION_STRING")
    if not cadena or not _texto_env("ACS_SENDER"):
        return False
    cadena = cadena.lower()
    return "endpoint=" in cadena and "accesskey=" in cadena


def correo_configurado():
    """Indica si hay ACS o SMTP configurado para enviar de verdad."""
    return acs_configurado() or bool(_texto_env("SMTP_HOST"))


def modo_demo():
    """Sin ACS ni SMTP configurado, el correo se muestra en consola."""
    return not correo_configurado()


def mostrar_enlace_demo():
    """El enlace solo se muestra cuando no hay un envío real configurado."""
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


def _enviar_acs(destinatario, asunto, texto):
    """Envía con Azure Communication Services Email.

    La importación es perezosa para que el proyecto funcione sin el paquete
    instalado (modo demo o SMTP en desarrollo).
    """
    from azure.communication.email import EmailClient

    cliente = EmailClient.from_connection_string(
        _texto_env("ACS_CONNECTION_STRING")
    )
    mensaje = {
        "senderAddress": _texto_env("ACS_SENDER"),
        "recipients": {"to": [{"address": destinatario}]},
        "content": {"subject": asunto, "plainText": texto},
    }
    cliente.begin_send(mensaje).result()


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
    """Envía un correo por ACS, por SMTP o lo imprime en modo demo.

    Devuelve ``True`` si el mensaje se entregó al proveedor o se mostró en
    consola; ``False`` si faltó el destinatario o falló el envío.
    """
    destinatario = (destinatario or "").strip()
    if not destinatario:
        return False

    if acs_configurado():
        try:
            _enviar_acs(destinatario, asunto, texto)
            return True
        except Exception as error:  # el SDK puede fallar por red o cuota
            _registro.warning(
                "No se pudo enviar el correo por ACS: %s", error
            )
            print(f"Advertencia: no se pudo enviar el correo: {error}")
            return False

    if _texto_env("SMTP_HOST"):
        try:
            _enviar_smtp(destinatario, asunto, texto)
            return True
        except (OSError, smtplib.SMTPException) as error:
            print(f"Advertencia: no se pudo enviar el correo: {error}")
            return False

    print("\n--- Correo (modo demo, no se envió) ---")
    print(f"Para: {destinatario}")
    print(f"Asunto: {asunto}")
    print(texto)
    print("--- Fin del correo ---\n")
    return True
