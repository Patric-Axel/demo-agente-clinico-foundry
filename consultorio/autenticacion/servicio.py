import re
from datetime import datetime

from consultorio.datos.conexion import obtener_conexion
from consultorio.seguridad.passwords import (
    generar_salt,
    hash_password,
    verificar_password,
)

LONGITUD_MINIMA_PASSWORD = 8

RE_DNI = re.compile(r"^\d{8}$")
RE_TELEFONO = re.compile(r"^[0-9+\-\s]{6,15}$")
RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _datos_usuario(fila, rol="paciente"):
    return {
        "id": fila["id"],
        "dni": fila["dni"],
        "nombre": fila["nombre"],
        "telefono": fila["telefono"],
        "email": fila["email"],
        "rol": rol,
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
        return (
            "La contraseña debe tener al menos "
            f"{LONGITUD_MINIMA_PASSWORD} caracteres."
        )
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
        recepcionista = conexion.execute(
            "SELECT id FROM recepcionistas WHERE dni = ?",
            (dni,),
        ).fetchone()
        if recepcionista:
            return {
                "success": False,
                "mensaje": "Ese DNI pertenece a una cuenta de recepcionista.",
            }

        existente = conexion.execute(
            "SELECT id, password_hash FROM pacientes WHERE dni = ?",
            (dni,),
        ).fetchone()

        if existente and existente["password_hash"]:
            return {
                "success": False,
                "mensaje": "Ya existe una cuenta con ese DNI.",
            }

        email_ocupado = conexion.execute(
            "SELECT id FROM pacientes WHERE email = ? AND dni <> ?",
            (email, dni),
        ).fetchone()
        if email_ocupado:
            return {
                "success": False,
                "mensaje": "Ese email ya está registrado.",
            }

        email_recepcionista = conexion.execute(
            "SELECT id FROM recepcionistas WHERE email = ?",
            (email,),
        ).fetchone()
        if email_recepcionista:
            return {
                "success": False,
                "mensaje": "Ese email ya está registrado.",
            }

        salt = generar_salt()
        password_hash = hash_password(password, salt)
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
                    (dni, nombre, telefono, email, password_hash,
                     password_salt, creado_en)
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
            "rol": "paciente",
        },
    }


def _fila_autenticada(conexion, tabla, dni, password):
    """Devuelve la fila si la contraseña coincide para la tabla indicada."""
    fila = conexion.execute(
        f"SELECT * FROM {tabla} WHERE dni = ?",
        (dni,),
    ).fetchone()

    if not fila:
        return None
    if not verificar_password(
        password, fila["password_salt"], fila["password_hash"]
    ):
        return None
    return fila


def autenticar(dni, password):
    """Valida DNI + contraseña en pacientes y recepcionistas.

    El login es unificado: el rol se detecta según la tabla donde coincida
    la credencial. Devuelve siempre el rol del usuario autenticado.
    """
    dni = (dni or "").strip()
    password = password or ""

    with obtener_conexion() as conexion:
        paciente = _fila_autenticada(conexion, "pacientes", dni, password)
        if paciente:
            return {
                "success": True,
                "usuario": _datos_usuario(paciente, "paciente"),
            }

        recepcionista = _fila_autenticada(
            conexion, "recepcionistas", dni, password
        )
        if recepcionista:
            return {
                "success": True,
                "usuario": _datos_usuario(recepcionista, "recepcionista"),
            }

    return {"success": False, "mensaje": "DNI o contraseña incorrectos."}
