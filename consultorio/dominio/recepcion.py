import re
from datetime import date, datetime, timedelta

from consultorio.datos.conexion import obtener_conexion
from consultorio.dominio.citas import (
    DURACION_SESION_MINUTOS,
    HORA_CIERRE,
    HORAS_VALIDAS,
    liberar_reservas_expiradas,
)

ESTADOS_CITA = ("reservado", "confirmado", "cancelado", "expirado")

RE_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_DNI = re.compile(r"^\d{8}$")
RE_HORA = re.compile(r"^\d{2}:\d{2}$")
RE_FOTO = re.compile(r"^[A-Za-z0-9._-]+$")

EXTENSIONES_FOTO = ("jpg", "jpeg", "png", "webp")
LONGITUD_MAXIMA_FOTO = 120

HORAS_FIN_VALIDAS = HORAS_VALIDAS + (HORA_CIERRE.strftime("%H:%M"),)


def _entero(valor, nombre):
    try:
        return int(valor), None
    except (TypeError, ValueError):
        return None, f"El campo {nombre} debe ser un número entero."


def _validar_fecha(texto):
    if not isinstance(texto, str) or not RE_FECHA.fullmatch(texto.strip()):
        return None, "La fecha debe tener el formato YYYY-MM-DD."
    try:
        fecha = datetime.strptime(texto.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None, "La fecha no es válida."
    return fecha.isoformat(), None


def _validar_texto_doctor(valor, nombre):
    texto = str(valor or "").strip()
    if len(texto) < 3:
        return None, f"El {nombre} debe tener al menos 3 caracteres."
    return texto, None


def _validar_hora_doctor(texto, nombre, horas_permitidas):
    if not isinstance(texto, str) or not RE_HORA.fullmatch(texto.strip()):
        return None, (
            f"La {nombre} debe tener el formato HH:MM, por ejemplo 09:00."
        )

    texto = texto.strip()
    if texto not in horas_permitidas:
        return None, (
            f"La {nombre} debe ser una hora exacta entre 08:00 y 18:00."
        )

    return datetime.strptime(texto, "%H:%M").time(), None


def _validar_foto(valor):
    """Valida el nombre del archivo de la foto; vacío se guarda como NULL.

    Solo se acepta el nombre, nunca una ruta o una URL: la imagen se sirve
    desde `web/estaticos/doctores/`.
    """
    texto = str(valor or "").strip()
    if not texto:
        return None, None

    if len(texto) > LONGITUD_MAXIMA_FOTO:
        return None, (
            "El nombre de la foto no puede superar "
            f"{LONGITUD_MAXIMA_FOTO} caracteres."
        )

    if not RE_FOTO.fullmatch(texto) or ".." in texto:
        return None, (
            "La foto debe ser solo el nombre del archivo, sin rutas ni "
            "caracteres especiales."
        )

    if "." not in texto:
        return None, "La foto debe incluir una extensión (jpg, png o webp)."

    if texto.rsplit(".", 1)[1].lower() not in EXTENSIONES_FOTO:
        return None, "La foto debe ser un archivo jpg, jpeg, png o webp."

    return texto, None


def _validar_horario_doctor(hora_inicio, hora_fin):
    inicio, error = _validar_hora_doctor(
        hora_inicio, "hora de inicio", HORAS_VALIDAS
    )
    if error:
        return None, None, error

    fin, error = _validar_hora_doctor(
        hora_fin, "hora de fin", HORAS_FIN_VALIDAS
    )
    if error:
        return None, None, error

    if fin <= inicio:
        return None, None, (
            "La hora de fin debe ser posterior a la hora de inicio."
        )

    duracion = datetime.combine(
        datetime.today(), fin
    ) - datetime.combine(datetime.today(), inicio)

    if duracion < timedelta(minutes=DURACION_SESION_MINUTOS):
        return None, None, (
            "El horario debe permitir sesiones de al menos "
            f"{DURACION_SESION_MINUTOS} minutos."
        )

    return inicio.strftime("%H:%M"), fin.strftime("%H:%M"), None


def listar_pacientes():
    """Devuelve todos los pacientes registrados, sin datos de login."""
    with obtener_conexion() as conexion:
        filas = conexion.execute("""
            SELECT id, dni, nombre, telefono, email, creado_en
            FROM pacientes
            ORDER BY id
        """).fetchall()

    pacientes = [
        {
            "id": fila["id"],
            "dni": fila["dni"],
            "nombre": fila["nombre"],
            "telefono": fila["telefono"],
            "email": fila["email"],
            "creado_en": fila["creado_en"],
        }
        for fila in filas
    ]

    return {
        "success": True,
        "total": len(pacientes),
        "pacientes": pacientes,
    }


def listar_citas(fecha=None, estado=None, doctor_id=None, dni=None):
    """Lista todas las citas del consultorio con filtros opcionales."""
    liberar_reservas_expiradas()

    condiciones = []
    parametros = []

    if fecha:
        fecha_iso, error = _validar_fecha(fecha)
        if error:
            return {"success": False, "mensaje": error}
        condiciones.append("c.fecha = ?")
        parametros.append(fecha_iso)

    if estado:
        estado = str(estado).strip().lower()
        if estado not in ESTADOS_CITA:
            return {
                "success": False,
                "mensaje": (
                    "El estado debe ser uno de: "
                    + ", ".join(ESTADOS_CITA)
                    + "."
                ),
            }
        condiciones.append("c.estado = ?")
        parametros.append(estado)

    if doctor_id not in (None, ""):
        doctor_id, error = _entero(doctor_id, "doctor_id")
        if error:
            return {"success": False, "mensaje": error}
        condiciones.append("c.doctor_id = ?")
        parametros.append(doctor_id)

    if dni:
        dni = str(dni).strip()
        if not RE_DNI.fullmatch(dni):
            return {
                "success": False,
                "mensaje": "El DNI debe tener 8 dígitos.",
            }
        condiciones.append("p.dni = ?")
        parametros.append(dni)

    where = ""
    if condiciones:
        where = "WHERE " + " AND ".join(condiciones)

    with obtener_conexion() as conexion:
        filas = conexion.execute(f"""
            SELECT
                c.id AS cita_id,
                c.paciente_id,
                p.nombre AS paciente,
                p.dni AS dni,
                c.doctor_id,
                d.nombre AS doctor,
                d.especialidad,
                c.fecha,
                c.hora,
                c.estado,
                c.reserva_expira_en
            FROM citas c
            INNER JOIN pacientes p ON c.paciente_id = p.id
            INNER JOIN doctores d ON c.doctor_id = d.id
            {where}
            ORDER BY c.fecha, c.hora, c.id
        """, parametros).fetchall()

    citas = [
        {
            "cita_id": fila["cita_id"],
            "paciente_id": fila["paciente_id"],
            "paciente": fila["paciente"],
            "dni": fila["dni"],
            "doctor_id": fila["doctor_id"],
            "doctor": fila["doctor"],
            "especialidad": fila["especialidad"],
            "fecha": fila["fecha"],
            "hora": fila["hora"],
            "estado": fila["estado"],
            "reserva_expira_en": fila["reserva_expira_en"],
        }
        for fila in filas
    ]

    return {
        "success": True,
        "total": len(citas),
        "citas": citas,
    }


def cancelar_cita_recepcionista(cita_id):
    """Cancela cualquier cita confirmada del consultorio.

    La recepcionista no está atada a un paciente: puede cancelar una cita
    confirmada de cualquiera. Las reservas temporales y expiradas no se
    cancelan (las primeras expiran solas y las segundas ya no ocupan horario).
    """
    liberar_reservas_expiradas()

    cita_id, error = _entero(cita_id, "cita_id")
    if error:
        return {"success": False, "mensaje": error}

    with obtener_conexion() as conexion:
        fila = conexion.execute("""
            SELECT
                c.id AS cita_id,
                c.estado,
                c.fecha,
                c.hora,
                c.paciente_id,
                p.nombre AS paciente,
                p.dni AS dni,
                c.doctor_id,
                d.nombre AS doctor,
                d.especialidad
            FROM citas c
            INNER JOIN pacientes p ON c.paciente_id = p.id
            INNER JOIN doctores d ON c.doctor_id = d.id
            WHERE c.id = ?
        """, (cita_id,)).fetchone()

        if not fila:
            return {
                "success": False,
                "mensaje": "No existe una cita con ese ID.",
            }

        if fila["estado"] == "cancelado":
            return {
                "success": False,
                "mensaje": "La cita ya está cancelada.",
            }

        if fila["estado"] != "confirmado":
            return {
                "success": False,
                "mensaje": "Solo se pueden cancelar citas confirmadas.",
            }

        conexion.execute("""
            UPDATE citas
            SET estado = 'cancelado', reserva_expira_en = NULL
            WHERE id = ?
        """, (cita_id,))

    return {
        "success": True,
        "cita_id": fila["cita_id"],
        "estado": "cancelado",
        "paciente": fila["paciente"],
        "dni": fila["dni"],
        "doctor": fila["doctor"],
        "especialidad": fila["especialidad"],
        "fecha": fila["fecha"],
        "hora": fila["hora"],
        "mensaje": "Cita cancelada. El horario quedó libre.",
    }


def registrar_doctor(nombre, especialidad, hora_inicio, hora_fin, foto=None):
    """Registra un doctor nuevo validando sus datos y horario."""
    nombre, error = _validar_texto_doctor(nombre, "nombre")
    if error:
        return {"success": False, "mensaje": error}

    especialidad, error = _validar_texto_doctor(
        especialidad, "especialidad"
    )
    if error:
        return {"success": False, "mensaje": error}

    hora_inicio, hora_fin, error = _validar_horario_doctor(
        hora_inicio, hora_fin
    )
    if error:
        return {"success": False, "mensaje": error}

    foto, error = _validar_foto(foto)
    if error:
        return {"success": False, "mensaje": error}

    with obtener_conexion() as conexion:
        cursor = conexion.execute("""
            INSERT INTO doctores
                (nombre, especialidad, hora_inicio, hora_fin, foto)
            VALUES (?, ?, ?, ?, ?)
        """, (nombre, especialidad, hora_inicio, hora_fin, foto))
        doctor_id = cursor.lastrowid

    return {
        "success": True,
        "doctor": {
            "id": doctor_id,
            "nombre": nombre,
            "especialidad": especialidad,
            "hora_inicio": hora_inicio,
            "hora_fin": hora_fin,
            "foto": foto,
        },
        "mensaje": "Doctor registrado correctamente.",
    }


def _conflictos_horario_doctor(conexion, doctor_id, hora_inicio, hora_fin):
    """Citas activas futuras que quedarían fuera del nuevo horario."""
    hoy = date.today().isoformat()
    filas = conexion.execute("""
        SELECT fecha, hora
        FROM citas
        WHERE doctor_id = ?
          AND estado IN ('reservado', 'confirmado')
          AND fecha >= ?
        ORDER BY fecha, hora
    """, (doctor_id, hoy)).fetchall()

    inicio = datetime.strptime(hora_inicio, "%H:%M").time()
    fin = datetime.strptime(hora_fin, "%H:%M").time()
    conflictos = []

    for fila in filas:
        fecha = datetime.strptime(fila["fecha"], "%Y-%m-%d").date()
        hora = datetime.strptime(fila["hora"], "%H:%M").time()
        inicio_cita = datetime.combine(fecha, hora)
        fin_cita = inicio_cita + timedelta(minutes=DURACION_SESION_MINUTOS)

        if (
            inicio_cita < datetime.combine(fecha, inicio)
            or fin_cita > datetime.combine(fecha, fin)
        ):
            conflictos.append({
                "fecha": fila["fecha"],
                "hora": fila["hora"],
            })

    return conflictos


def actualizar_doctor(
    doctor_id,
    nombre=None,
    especialidad=None,
    hora_inicio=None,
    hora_fin=None,
    foto=None,
):
    """Actualiza parcialmente un doctor.

    Si cambia su horario, se rechaza cuando alguna cita activa futura
    quedaría fuera del nuevo rango.
    """
    liberar_reservas_expiradas()

    doctor_id, error = _entero(doctor_id, "doctor_id")
    if error:
        return {"success": False, "mensaje": error}

    if all(
        campo is None
        for campo in (nombre, especialidad, hora_inicio, hora_fin, foto)
    ):
        return {
            "success": False,
            "mensaje": "Debe indicar al menos un campo a actualizar.",
        }

    with obtener_conexion() as conexion:
        fila = conexion.execute("""
            SELECT id, nombre, especialidad, hora_inicio, hora_fin, foto
            FROM doctores
            WHERE id = ?
        """, (doctor_id,)).fetchone()

        if not fila:
            return {"success": False, "mensaje": "Doctor no encontrado."}

        if nombre is not None:
            nuevo_nombre, error = _validar_texto_doctor(nombre, "nombre")
            if error:
                return {"success": False, "mensaje": error}
        else:
            nuevo_nombre = fila["nombre"]

        if especialidad is not None:
            nueva_especialidad, error = _validar_texto_doctor(
                especialidad, "especialidad"
            )
            if error:
                return {"success": False, "mensaje": error}
        else:
            nueva_especialidad = fila["especialidad"]

        if foto is not None:
            nueva_foto, error = _validar_foto(foto)
            if error:
                return {"success": False, "mensaje": error}
        else:
            nueva_foto = fila["foto"]

        inicio_ingresado = (
            fila["hora_inicio"] if hora_inicio is None else hora_inicio
        )
        fin_ingresado = (
            fila["hora_fin"] if hora_fin is None else hora_fin
        )

        nuevo_inicio, nuevo_fin, error = _validar_horario_doctor(
            inicio_ingresado, fin_ingresado
        )
        if error:
            return {"success": False, "mensaje": error}

        if (
            nuevo_inicio != fila["hora_inicio"]
            or nuevo_fin != fila["hora_fin"]
        ):
            conflictos = _conflictos_horario_doctor(
                conexion, doctor_id, nuevo_inicio, nuevo_fin
            )
            if conflictos:
                primera = conflictos[0]
                return {
                    "success": False,
                    "mensaje": (
                        "No se puede actualizar el horario: "
                        f"{len(conflictos)} cita(s) futura(s) quedarían "
                        "fuera del nuevo horario. "
                        f"Primera: {primera['fecha']} {primera['hora']}."
                    ),
                }

        conexion.execute("""
            UPDATE doctores
            SET nombre = ?, especialidad = ?, hora_inicio = ?, hora_fin = ?,
                foto = ?
            WHERE id = ?
        """, (
            nuevo_nombre,
            nueva_especialidad,
            nuevo_inicio,
            nuevo_fin,
            nueva_foto,
            doctor_id,
        ))

    return {
        "success": True,
        "doctor": {
            "id": doctor_id,
            "nombre": nuevo_nombre,
            "especialidad": nueva_especialidad,
            "hora_inicio": nuevo_inicio,
            "hora_fin": nuevo_fin,
            "foto": nueva_foto,
        },
        "mensaje": "Doctor actualizado correctamente.",
    }




