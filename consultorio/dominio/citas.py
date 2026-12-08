import re
import sqlite3
import unicodedata
from datetime import date, datetime, time, timedelta

from consultorio.datos.conexion import obtener_conexion

HORA_APERTURA = time(8, 0)
HORA_CIERRE = time(18, 0)
DURACION_SESION_MINUTOS = 45
RESERVA_TTL_MINUTOS = 5
CANCELACION_MINIMA_HORAS = 24

# Catálogo público de la vista del paciente.
POR_PAGINA_CATALOGO = 6
MAXIMO_POR_PAGINA_CATALOGO = 24
LONGITUD_MAXIMA_BUSQUEDA = 80

# Las citas solo empiezan en horas exactas dentro del horario de atención.
HORAS_VALIDAS = tuple(f"{hora:02d}:00" for hora in range(8, 18))

FORMATO_FECHA = "%Y-%m-%d"
FORMATO_HORA = "%H:%M"

RE_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_HORA = re.compile(r"^\d{2}:\d{2}$")


def _ahora_iso():
    return datetime.now().isoformat(timespec="seconds")


def _entero(valor, nombre):
    try:
        return int(valor), None
    except (TypeError, ValueError):
        return None, f"El campo {nombre} debe ser un número entero."


def _parse_fecha(texto):
    if not isinstance(texto, str) or not RE_FECHA.fullmatch(texto.strip()):
        return None, "La fecha debe tener el formato YYYY-MM-DD."
    try:
        return datetime.strptime(texto.strip(), FORMATO_FECHA).date(), None
    except ValueError:
        return None, "La fecha no es válida."


def _parse_hora(texto):
    if not isinstance(texto, str) or not RE_HORA.fullmatch(texto.strip()):
        return None, "La hora debe tener el formato HH:MM, por ejemplo 10:00."
    texto = texto.strip()
    if texto not in HORAS_VALIDAS:
        return None, (
            "La cita debe iniciar en una hora exacta entre "
            f"{HORAS_VALIDAS[0]} y {HORAS_VALIDAS[-1]}."
        )
    return datetime.strptime(texto, FORMATO_HORA).time(), None


def _obtener_doctor(conexion, doctor_id):
    return conexion.execute("""
        SELECT id, nombre, especialidad, hora_inicio, hora_fin
        FROM doctores
        WHERE id = ?
    """, (doctor_id,)).fetchone()


def _slot_en_horario_doctor(doctor, fecha_dt, hora_dt):
    inicio = datetime.combine(
        fecha_dt, datetime.strptime(doctor["hora_inicio"], FORMATO_HORA).time()
    )
    fin = datetime.combine(
        fecha_dt, datetime.strptime(doctor["hora_fin"], FORMATO_HORA).time()
    )
    slot = datetime.combine(fecha_dt, hora_dt)

    fin_sesion = slot + timedelta(minutes=DURACION_SESION_MINUTOS)
    if slot < inicio or fin_sesion > fin:
        return (
            f"El doctor {doctor['nombre']} atiende de "
            f"{doctor['hora_inicio']} a {doctor['hora_fin']} y cada sesión "
            f"dura {DURACION_SESION_MINUTOS} minutos."
        )
    return None


def liberar_reservas_expiradas():
    """Marca como expiradas las reservas cuyo plazo de confirmación venció."""
    with obtener_conexion() as conexion:
        conexion.execute("""
            UPDATE citas
            SET estado = 'expirado'
            WHERE estado = 'reservado'
              AND (reserva_expira_en IS NULL OR reserva_expira_en < ?)
        """, (_ahora_iso(),))


def listar_doctores():
    """Consulta los doctores registrados, horarios y especialidades."""
    with obtener_conexion() as conexion:
        filas = conexion.execute("""
            SELECT id, nombre, especialidad, hora_inicio, hora_fin, foto
            FROM doctores
            ORDER BY id
        """).fetchall()

    doctores = [
        {
            "id": fila["id"],
            "nombre": fila["nombre"],
            "especialidad": fila["especialidad"],
            "hora_inicio": fila["hora_inicio"],
            "hora_fin": fila["hora_fin"],
            "foto": fila["foto"],
        }
        for fila in filas
    ]

    return {
        "success": True,
        "total": len(doctores),
        "duracion_sesion_minutos": DURACION_SESION_MINUTOS,
        "doctores": doctores,
    }


def _normalizar_texto(texto):
    """Minúsculas y sin acentos, para buscar «maria» y encontrar «María»."""
    descompuesto = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(
        caracter
        for caracter in descompuesto
        if not unicodedata.combining(caracter)
    ).casefold()


def _entero_positivo(valor, predeterminado):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return predeterminado
    return numero if numero > 0 else predeterminado


def catalogo_doctores(
    consulta=None,
    especialidad=None,
    pagina=1,
    por_pagina=POR_PAGINA_CATALOGO,
):
    """Catálogo público con búsqueda por nombre, filtro y paginación.

    La búsqueda por nombre se hace en Python para ignorar acentos
    («maria» encuentra «María»), algo que `LIKE` en SQLite no resuelve
    con caracteres no ASCII.
    """
    texto = str(consulta or "").strip()[:LONGITUD_MAXIMA_BUSQUEDA]
    texto_normalizado = _normalizar_texto(texto)
    filtro_especialidad = str(especialidad or "").strip()

    pagina = _entero_positivo(pagina, 1)
    por_pagina = _entero_positivo(por_pagina, POR_PAGINA_CATALOGO)
    por_pagina = min(por_pagina, MAXIMO_POR_PAGINA_CATALOGO)

    with obtener_conexion() as conexion:
        filas = conexion.execute("""
            SELECT id, nombre, especialidad, hora_inicio, hora_fin, foto
            FROM doctores
            ORDER BY nombre
        """).fetchall()

    doctores = [
        {
            "id": fila["id"],
            "nombre": fila["nombre"],
            "especialidad": fila["especialidad"],
            "hora_inicio": fila["hora_inicio"],
            "hora_fin": fila["hora_fin"],
            "foto": fila["foto"],
        }
        for fila in filas
    ]

    especialidades = sorted(
        {doctor["especialidad"] for doctor in doctores},
        key=_normalizar_texto,
    )

    if filtro_especialidad:
        doctores = [
            doctor
            for doctor in doctores
            if _normalizar_texto(doctor["especialidad"])
            == _normalizar_texto(filtro_especialidad)
        ]

    if texto_normalizado:
        doctores = [
            doctor
            for doctor in doctores
            if texto_normalizado in _normalizar_texto(doctor["nombre"])
        ]

    doctores.sort(key=lambda doctor: _normalizar_texto(doctor["nombre"]))

    total = len(doctores)
    paginas = max(1, (total + por_pagina - 1) // por_pagina)
    pagina = min(pagina, paginas)
    inicio = (pagina - 1) * por_pagina

    return {
        "success": True,
        "total": total,
        "pagina": pagina,
        "paginas": paginas,
        "por_pagina": por_pagina,
        "especialidades": especialidades,
        "doctores": doctores[inicio:inicio + por_pagina],
    }


def consultar_disponibilidad(doctor_id, fecha):
    """Lista los horarios libres de un doctor para una fecha."""
    liberar_reservas_expiradas()

    doctor_id, error = _entero(doctor_id, "doctor_id")
    if error:
        return {"success": False, "mensaje": error}

    fecha_dt, error = _parse_fecha(fecha)
    if error:
        return {"success": False, "mensaje": error}

    if fecha_dt < date.today():
        return {
            "success": False,
            "mensaje": "No se puede consultar una fecha pasada.",
        }

    with obtener_conexion() as conexion:
        doctor = _obtener_doctor(conexion, doctor_id)
        if not doctor:
            return {"success": False, "mensaje": "Doctor no encontrado."}

        # La restricción es global: ninguna cita activa puede repetir
        # fecha y hora.
        ocupadas = {
            fila["hora"]
            for fila in conexion.execute("""
                SELECT hora
                FROM citas
                WHERE fecha = ?
                  AND estado IN ('reservado', 'confirmado')
            """, (fecha_dt.isoformat(),)).fetchall()
        }

    ahora = datetime.now()
    slots = []

    for hora_texto in HORAS_VALIDAS:
        hora_dt = datetime.strptime(hora_texto, FORMATO_HORA).time()
        slot_dt = datetime.combine(fecha_dt, hora_dt)

        if slot_dt <= ahora:
            continue
        if _slot_en_horario_doctor(doctor, fecha_dt, hora_dt):
            continue
        if hora_texto in ocupadas:
            continue

        slots.append(hora_texto)

    return {
        "success": True,
        "doctor_id": doctor["id"],
        "doctor": doctor["nombre"],
        "especialidad": doctor["especialidad"],
        "fecha": fecha_dt.isoformat(),
        "duracion_sesion_minutos": DURACION_SESION_MINUTOS,
        "slots_disponibles": slots,
        "mensaje": (
            "Hay horarios disponibles."
            if slots
            else "No quedan horarios disponibles para ese doctor en esa fecha."
        ),
    }


def reservar_cita(paciente_id, doctor_id, fecha, hora):
    """Crea una reserva temporal (5 minutos) para el paciente autenticado."""
    liberar_reservas_expiradas()

    doctor_id, error = _entero(doctor_id, "doctor_id")
    if error:
        return {"success": False, "mensaje": error}

    fecha_dt, error = _parse_fecha(fecha)
    if error:
        return {"success": False, "mensaje": error}

    hora_dt, error = _parse_hora(hora)
    if error:
        return {"success": False, "mensaje": error}

    if fecha_dt < date.today():
        return {
            "success": False,
            "mensaje": "No se pueden agendar citas en fechas pasadas.",
        }

    slot_dt = datetime.combine(fecha_dt, hora_dt)
    if slot_dt <= datetime.now():
        return {
            "success": False,
            "mensaje": "Ese horario ya pasó. Elige otro.",
        }

    with obtener_conexion() as conexion:
        doctor = _obtener_doctor(conexion, doctor_id)
        if not doctor:
            return {"success": False, "mensaje": "Doctor no encontrado."}

        error = _slot_en_horario_doctor(doctor, fecha_dt, hora_dt)
        if error:
            return {"success": False, "mensaje": error}

        expira_en = (
            datetime.now() + timedelta(minutes=RESERVA_TTL_MINUTOS)
        ).isoformat(timespec="seconds")

        try:
            cursor = conexion.execute("""
                INSERT INTO citas
                    (paciente_id, doctor_id, fecha, hora, estado,
                     reserva_expira_en, creado_en)
                VALUES (?, ?, ?, ?, 'reservado', ?, ?)
            """, (
                paciente_id,
                doctor_id,
                fecha_dt.isoformat(),
                hora_dt.strftime(FORMATO_HORA),
                expira_en,
                _ahora_iso(),
            ))
        except sqlite3.IntegrityError as error:
            if "UNIQUE" in str(error).upper():
                return {
                    "success": False,
                    "mensaje": (
                        "Ese horario ya fue reservado. "
                        "Elige otro horario disponible."
                    ),
                }
            return {
                "success": False,
                "mensaje": (
                    "No se pudo guardar la reserva. Verifica los datos "
                    "del paciente."
                ),
            }

        cita_id = cursor.lastrowid

    return {
        "success": True,
        "cita_id": cita_id,
        "estado": "reservado",
        "doctor": doctor["nombre"],
        "fecha": fecha_dt.isoformat(),
        "hora": hora_dt.strftime(FORMATO_HORA),
        "reserva_expira_en": expira_en,
        "mensaje": (
            f"Reserva temporal creada por {RESERVA_TTL_MINUTOS} minutos. "
            "Pide al paciente que confirme antes de que expire."
        ),
    }


def confirmar_cita(paciente_id, cita_id):
    """Confirma una reserva temporal del propio paciente."""
    liberar_reservas_expiradas()

    cita_id, error = _entero(cita_id, "cita_id")
    if error:
        return {"success": False, "mensaje": error}

    with obtener_conexion() as conexion:
        fila = conexion.execute("""
            SELECT id, estado, reserva_expira_en
            FROM citas
            WHERE id = ? AND paciente_id = ?
        """, (cita_id, paciente_id)).fetchone()

        if not fila:
            return {
                "success": False,
                "mensaje": "No existe una cita tuya con ese ID.",
            }

        if fila["estado"] == "confirmado":
            return {
                "success": False,
                "mensaje": "La cita ya estaba confirmada.",
            }
        if fila["estado"] == "cancelado":
            return {"success": False, "mensaje": "La cita está cancelada."}
        if fila["estado"] == "expirado":
            return {
                "success": False,
                "mensaje": "La reserva expiró. Vuelve a reservar el horario.",
            }

        if (fila["reserva_expira_en"] or "") < _ahora_iso():
            conexion.execute(
                "UPDATE citas SET estado = 'expirado' WHERE id = ?",
                (cita_id,),
            )
            return {
                "success": False,
                "mensaje": "La reserva expiró. Vuelve a reservar el horario.",
            }

        conexion.execute("""
            UPDATE citas
            SET estado = 'confirmado', reserva_expira_en = NULL
            WHERE id = ? AND paciente_id = ?
        """, (cita_id, paciente_id))

    return {
        "success": True,
        "cita_id": cita_id,
        "estado": "confirmado",
        "mensaje": "Cita confirmada correctamente.",
    }


def cancelar_cita(paciente_id, cita_id):
    """Cancela una cita confirmada del propio paciente.

    El paciente debe avisar con al menos 24 horas de anticipación. Si falta
    menos, la cancelación se deriva a recepción.
    """
    liberar_reservas_expiradas()

    cita_id, error = _entero(cita_id, "cita_id")
    if error:
        return {"success": False, "mensaje": error}

    with obtener_conexion() as conexion:
        fila = conexion.execute("""
            SELECT id, estado, fecha, hora
            FROM citas
            WHERE id = ? AND paciente_id = ?
        """, (cita_id, paciente_id)).fetchone()

        if not fila:
            return {
                "success": False,
                "mensaje": "No existe una cita tuya con ese ID.",
            }

        if fila["estado"] == "cancelado":
            return {"success": False, "mensaje": "La cita ya está cancelada."}
        if fila["estado"] != "confirmado":
            return {
                "success": False,
                "mensaje": "Solo se pueden cancelar citas confirmadas.",
            }

        fecha_cita = datetime.strptime(fila["fecha"], FORMATO_FECHA).date()
        hora_cita = datetime.strptime(fila["hora"], FORMATO_HORA).time()
        inicio_cita = datetime.combine(fecha_cita, hora_cita)

        if inicio_cita - datetime.now() < timedelta(
            hours=CANCELACION_MINIMA_HORAS
        ):
            return {
                "success": False,
                "mensaje": (
                    "No se puede cancelar una cita con menos de "
                    f"{CANCELACION_MINIMA_HORAS} horas de anticipación. "
                    "Contacta a recepción para que te ayuden a cancelarla "
                    "o reprogramarla."
                ),
            }

        conexion.execute("""
            UPDATE citas
            SET estado = 'cancelado', reserva_expira_en = NULL
            WHERE id = ? AND paciente_id = ?
        """, (cita_id, paciente_id))

    return {
        "success": True,
        "cita_id": cita_id,
        "estado": "cancelado",
        "mensaje": "Cita cancelada. El horario quedó libre.",
    }


def listar_citas_paciente(paciente_id):
    """Devuelve solo las citas del paciente autenticado."""
    liberar_reservas_expiradas()

    with obtener_conexion() as conexion:
        filas = conexion.execute("""
            SELECT
                c.id AS cita_id,
                c.fecha,
                c.hora,
                c.estado,
                c.reserva_expira_en,
                d.nombre AS doctor,
                d.especialidad
            FROM citas c
            INNER JOIN doctores d ON c.doctor_id = d.id
            WHERE c.paciente_id = ?
            ORDER BY c.fecha, c.hora
        """, (paciente_id,)).fetchall()

    citas = [
        {
            "cita_id": fila["cita_id"],
            "fecha": fila["fecha"],
            "hora": fila["hora"],
            "estado": fila["estado"],
            "reserva_expira_en": fila["reserva_expira_en"],
            "doctor": fila["doctor"],
            "especialidad": fila["especialidad"],
        }
        for fila in filas
    ]

    return {
        "success": True,
        "total": len(citas),
        "citas": citas,
    }


def obtener_datos_paciente(paciente_id):
    """Datos del paciente autenticado (sin hash ni salt)."""
    with obtener_conexion() as conexion:
        fila = conexion.execute("""
            SELECT id, dni, nombre, telefono, email
            FROM pacientes
            WHERE id = ?
        """, (paciente_id,)).fetchone()

    if not fila:
        return {"success": False, "mensaje": "Paciente no encontrado."}

    return {
        "success": True,
        "paciente": {
            "id": fila["id"],
            "dni": fila["dni"],
            "nombre": fila["nombre"],
            "telefono": fila["telefono"],
            "email": fila["email"],
        },
    }
