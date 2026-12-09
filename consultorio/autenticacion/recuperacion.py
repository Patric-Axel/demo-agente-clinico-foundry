"""Recuperación de contraseña mediante un enlace enviado por correo."""

import hashlib
import os
import secrets
from datetime import datetime, timedelta

from consultorio.autenticacion.servicio import LONGITUD_MINIMA_PASSWORD
from consultorio.datos.conexion import obtener_conexion
from consultorio.notificaciones import correo
from consultorio.seguridad.passwords import generar_salt, hash_password

MENSAJE_GENERICO = (
    "Si el DNI y el correo coinciden con una cuenta, enviamos un enlace "
    "para restablecer la contraseña. Revisa tu correo."
)
MENSAJE_TOKEN_INVALIDO = "El enlace no es válido o ya expiró."

TTL_MINUTOS = 30
MAX_SOLICITUDES = 3
VENTANA_MINUTOS = 15


def _ahora():
    return datetime.now().replace(microsecond=0)


def _iso(momento):
    return momento.isoformat(timespec="seconds")


def ttl_minutos():
    """Vigencia del enlace en minutos (configurable por entorno)."""
    try:
        return max(1, int(os.getenv("RECUPERACION_TTL_MINUTOS", TTL_MINUTOS)))
    except ValueError:
        return TTL_MINUTOS


def _hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _normalizar(dni, email):
    return (dni or "").strip(), (email or "").strip().lower()


def _cuenta_por_dni_email(conexion, dni, email):
    """Devuelve (rol, fila) solo si la cuenta tiene contraseña activa."""
    for rol, tabla in (
        ("paciente", "pacientes"),
        ("recepcionista", "recepcionistas"),
    ):
        fila = conexion.execute(
            f"SELECT id, nombre, email FROM {tabla} "
            "WHERE dni = ? AND LOWER(email) = ? "
            "AND password_hash IS NOT NULL",
            (dni, email),
        ).fetchone()
        if fila:
            return rol, fila
    return None, None


def _demasiadas_solicitudes(conexion, rol, usuario_id, desde):
    total = conexion.execute(
        "SELECT COUNT(*) FROM recuperaciones_password "
        "WHERE rol = ? AND usuario_id = ? AND creado_en >= ?",
        (rol, usuario_id, _iso(desde)),
    ).fetchone()[0]
    return total >= MAX_SOLICITUDES


def _resultado_generico(enlace_demo=None):
    return {
        "success": True,
        "mensaje": MENSAJE_GENERICO,
        "enlace_demo": enlace_demo,
    }


def solicitar_recuperacion(dni, email, base_url, enviar=None):
    """Genera un token de un solo uso y envía el enlace al correo.

    La respuesta es siempre la misma para no revelar si la cuenta existe.
    ``enviar`` permite inyectar el envío en las pruebas.
    """
    dni, email = _normalizar(dni, email)
    if not dni or not email:
        return _resultado_generico()

    enviar = enviar or correo.enviar_correo
    ahora = _ahora()
    nombre = None
    email_destino = None
    enlace = None

    with obtener_conexion() as conexion:
        conexion.execute(
            "DELETE FROM recuperaciones_password WHERE expira_en < ?",
            (_iso(ahora),),
        )

        rol, fila = _cuenta_por_dni_email(conexion, dni, email)
        if not fila:
            return _resultado_generico()

        desde = ahora - timedelta(minutes=VENTANA_MINUTOS)
        if _demasiadas_solicitudes(conexion, rol, fila["id"], desde):
            return _resultado_generico()

        # Un solo token activo por usuario.
        conexion.execute(
            "UPDATE recuperaciones_password SET usado_en = ? "
            "WHERE rol = ? AND usuario_id = ? AND usado_en IS NULL",
            (_iso(ahora), rol, fila["id"]),
        )

        token = secrets.token_urlsafe(32)
        minutos = ttl_minutos()
        conexion.execute(
            "INSERT INTO recuperaciones_password "
            "(rol, usuario_id, email, token_hash, creado_en, expira_en) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                rol,
                fila["id"],
                email,
                _hash_token(token),
                _iso(ahora),
                _iso(ahora + timedelta(minutes=minutos)),
            ),
        )
        nombre = fila["nombre"]
        email_destino = fila["email"]
        enlace = correo.construir_enlace(base_url, token)

    asunto, texto = correo.mensaje_recuperacion(nombre, enlace, minutos)
    enviar(email_destino, asunto, texto)

    enlace_demo = enlace if correo.mostrar_enlace_demo() else None
    return _resultado_generico(enlace_demo)


def validar_token(token):
    """Comprueba que el token exista, no esté usado y no haya expirado."""
    token = (token or "").strip()
    if not token:
        return {"valido": False}

    with obtener_conexion() as conexion:
        fila = conexion.execute(
            "SELECT rol, usuario_id FROM recuperaciones_password "
            "WHERE token_hash = ? AND usado_en IS NULL AND expira_en > ?",
            (_hash_token(token), _iso(_ahora())),
        ).fetchone()
        if not fila:
            return {"valido": False}

        tabla = (
            "pacientes" if fila["rol"] == "paciente" else "recepcionistas"
        )
        usuario = conexion.execute(
            f"SELECT nombre FROM {tabla} WHERE id = ?",
            (fila["usuario_id"],),
        ).fetchone()
        if not usuario:
            return {"valido": False}

        return {
            "valido": True,
            "nombre": usuario["nombre"],
            "rol": fila["rol"],
        }


def restablecer_password(token, password):
    """Consume el token y actualiza la contraseña del usuario."""
    token = (token or "").strip()
    password = password or ""

    if len(password) < LONGITUD_MINIMA_PASSWORD:
        return {
            "success": False,
            "mensaje": (
                "La contraseña debe tener al menos "
                f"{LONGITUD_MINIMA_PASSWORD} caracteres."
            ),
        }
    if not token:
        return {"success": False, "mensaje": MENSAJE_TOKEN_INVALIDO}

    ahora = _ahora()
    with obtener_conexion() as conexion:
        fila = conexion.execute(
            "SELECT id, rol, usuario_id FROM recuperaciones_password "
            "WHERE token_hash = ? AND usado_en IS NULL AND expira_en > ?",
            (_hash_token(token), _iso(ahora)),
        ).fetchone()
        if not fila:
            return {"success": False, "mensaje": MENSAJE_TOKEN_INVALIDO}

        # Consumo atómico: solo una petición puede marcar el token como usado.
        cursor = conexion.execute(
            "UPDATE recuperaciones_password SET usado_en = ? "
            "WHERE id = ? AND usado_en IS NULL",
            (_iso(ahora), fila["id"]),
        )
        if cursor.rowcount != 1:
            return {"success": False, "mensaje": MENSAJE_TOKEN_INVALIDO}

        tabla = (
            "pacientes" if fila["rol"] == "paciente" else "recepcionistas"
        )
        salt = generar_salt()
        conexion.execute(
            f"UPDATE {tabla} SET password_hash = ?, password_salt = ? "
            "WHERE id = ?",
            (hash_password(password, salt), salt, fila["usuario_id"]),
        )

        # Cualquier otro token pendiente deja de servir.
        conexion.execute(
            "UPDATE recuperaciones_password SET usado_en = ? "
            "WHERE rol = ? AND usuario_id = ? AND usado_en IS NULL",
            (_iso(ahora), fila["rol"], fila["usuario_id"]),
        )

    return {
        "success": True,
        "mensaje": "Tu contraseña se actualizó. Ya puedes iniciar sesión.",
    }
