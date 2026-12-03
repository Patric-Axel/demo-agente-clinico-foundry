import hashlib
import hmac
import os
import re
from datetime import datetime

from database import obtener_conexion

ITERACIONES_PBKDF2 = 200_000
LONGITUD_MINIMA_PASSWORD = 8

RE_DNI = re.compile(r"^\d{8}$")
RE_TELEFONO = re.compile(r"^[0-9+\-\s]{6,15}$")
RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _generar_salt():
    return os.urandom(16).hex()


def _hash_password(password, salt_hex):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        ITERACIONES_PBKDF2,
    ).hex()


def _datos_usuario(fila):
    return {
        "id": fila["id"],
        "dni": fila["dni"],
        "nombre": fila["nombre"],
        "telefono": fila["telefono"],
        "email": fila["email"],
    }


def _validar_registro(dni, nombre, telefono, email, password):
    if not RE_DNI.fullmatch(dni):
        return "El DNI debe tener 8 dígitos."
    if len(nombre) < 3:
        return "El nombre completo es obligatorio."
    if not RE_TELEFONO.fullmatch(telefono):
        return "El teléfono no es válido."
    if not RE_EMAIL.fullmatch(email):
        return "El email no es válido."
    if len(password) < LONGITUD_MINIMA_PASSWORD:
        return f"La contraseña debe tener al menos {LONGITUD_MINIMA_PASSWORD} caracteres."
    return None


def registrar_usuario(dni, nombre, telefono, email, password):
    """Registra un paciente. Devuelve success/mensaje y el usuario creado."""
    dni = (dni or "").strip()
    nombre = (nombre or "").strip()
    telefono = (telefono or "").strip()
    email = (email or "").strip().lower()
    password = password or ""

    error = _validar_registro(dni, nombre, telefono, email, password)
    if error:
        return {"success": False, "mensaje": error}

    with obtener_conexion() as conexion:
        existente = conexion.execute(
            "SELECT id, password_hash FROM pacientes WHERE dni = ?",
            (dni,),
        ).fetchone()

        if existente and existente["password_hash"]:
            return {"success": False, "mensaje": "Ya existe una cuenta con ese DNI."}

        email_ocupado = conexion.execute(
            "SELECT id FROM pacientes WHERE email = ? AND dni <> ?",
            (email, dni),
        ).fetchone()
        if email_ocupado:
            return {"success": False, "mensaje": "Ese email ya está registrado."}

        salt = _generar_salt()
        password_hash = _hash_password(password, salt)
        ahora = datetime.now().isoformat(timespec="seconds")

        if existente:
            # Paciente demo creado antes del login: se activa su cuenta.
            conexion.execute("""
                UPDATE pacientes
                SET nombre = ?, telefono = ?, email = ?,
                    password_hash = ?, password_salt = ?, creado_en = ?
                WHERE id = ?
            """, (
                nombre,
                telefono,
                email,
                password_hash,
                salt,
                ahora,
                existente["id"],
            ))
            paciente_id = existente["id"]
        else:
            cursor = conexion.execute("""
                INSERT INTO pacientes
                    (dni, nombre, telefono, email, password_hash, password_salt, creado_en)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                dni,
                nombre,
                telefono,
                email,
                password_hash,
                salt,
                ahora,
            ))
            paciente_id = cursor.lastrowid

    return {
        "success": True,
        "usuario": {
            "id": paciente_id,
            "dni": dni,
            "nombre": nombre,
            "telefono": telefono,
            "email": email,
        },
    }


def autenticar(dni, password):
    """Valida DNI + contraseña. Devuelve el usuario autenticado."""
    dni = (dni or "").strip()
    password = password or ""

    with obtener_conexion() as conexion:
        fila = conexion.execute(
            "SELECT * FROM pacientes WHERE dni = ?",
            (dni,),
        ).fetchone()

    if not fila or not fila["password_hash"] or not fila["password_salt"]:
        return {"success": False, "mensaje": "DNI o contraseña incorrectos."}

    calculado = _hash_password(password, fila["password_salt"])
    if not hmac.compare_digest(calculado, fila["password_hash"]):
        return {"success": False, "mensaje": "DNI o contraseña incorrectos."}

    return {"success": True, "usuario": _datos_usuario(fila)}
