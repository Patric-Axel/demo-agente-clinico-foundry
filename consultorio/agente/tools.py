from consultorio.agente.conocimiento import buscar_conocimiento
from consultorio.dominio.citas import (
    cancelar_cita,
    confirmar_cita,
    consultar_disponibilidad,
    listar_citas_paciente,
    listar_doctores,
    obtener_datos_paciente,
    reservar_cita,
)

TOOLS = [
    {
        "type": "function",
        "name": "listar_doctores",
        "description": (
            "Consulta todos los doctores registrados en el consultorio, "
            "sus especialidades y horarios de atención."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "type": "function",
        "name": "consultar_disponibilidad",
        "description": (
            "Devuelve los horarios libres de un doctor para una fecha. "
            "Los horarios son horas exactas entre 08:00 y 17:00 y cada "
            "sesión dura 45 minutos."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "doctor_id": {
                    "type": "integer",
                    "description": "ID del doctor.",
                },
                "fecha": {
                    "type": "string",
                    "description": "Fecha en formato YYYY-MM-DD.",
                },
            },
            "required": ["doctor_id", "fecha"],
        },
    },
    {
        "type": "function",
        "name": "reservar_cita",
        "description": (
            "Crea una reserva temporal de 5 minutos para el paciente "
            "autenticado. No confirma la cita: después hay que pedir "
            "confirmación y llamar a confirmar_cita."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "doctor_id": {
                    "type": "integer",
                    "description": "ID del doctor.",
                },
                "fecha": {
                    "type": "string",
                    "description": "Fecha en formato YYYY-MM-DD.",
                },
                "hora": {
                    "type": "string",
                    "description": (
                        "Hora exacta en formato HH:MM tomada de "
                        "consultar_disponibilidad."
                    ),
                },
            },
            "required": ["doctor_id", "fecha", "hora"],
        },
    },
    {
        "type": "function",
        "name": "confirmar_cita",
        "description": (
            "Confirma una reserva temporal del paciente autenticado. "
            "Solo funciona si la reserva sigue vigente."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "cita_id": {
                    "type": "integer",
                    "description": "ID de la cita devuelto por reservar_cita.",
                },
            },
            "required": ["cita_id"],
        },
    },
    {
        "type": "function",
        "name": "cancelar_cita",
        "description": (
            "Cancela una cita del paciente autenticado. Solo se pueden "
            "cancelar citas en estado confirmado y con al menos 24 horas "
            "de anticipación. Si faltan menos de 24 horas, deriva al "
            "paciente a recepción."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "cita_id": {
                    "type": "integer",
                    "description": "ID de la cita que se desea cancelar.",
                },
            },
            "required": ["cita_id"],
        },
    },
    {
        "type": "function",
        "name": "mis_citas",
        "description": (
            "Lista las citas del paciente autenticado con su estado."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "type": "function",
        "name": "mis_datos",
        "description": (
            "Devuelve los datos de contacto del paciente autenticado."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "type": "function",
        "name": "buscar_conocimiento",
        "description": (
            "Busca en los documentos públicos del consultorio: políticas, "
            "servicios, procedimientos y perfiles profesionales de los "
            "doctores. Úsala para responder preguntas sobre esos temas y "
            "cita siempre la fuente. No contiene historias clínicas ni "
            "datos de pacientes."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "consulta": {
                    "type": "string",
                    "description": (
                        "Texto a buscar, en español y con las palabras "
                        "clave del tema."
                    ),
                },
            },
            "required": ["consulta"],
        },
    },
]


def crear_funciones(paciente_id):
    """Vincula cada herramienta al paciente de la sesión actual.

    El modelo nunca recibe ni puede enviar el paciente_id: así no puede
    consultar ni modificar datos de otras personas.
    """
    return {
        "listar_doctores": listar_doctores,
        "consultar_disponibilidad": consultar_disponibilidad,
        "reservar_cita": (
            lambda doctor_id, fecha, hora: reservar_cita(
                paciente_id, doctor_id, fecha, hora
            )
        ),
        "confirmar_cita": (
            lambda cita_id: confirmar_cita(paciente_id, cita_id)
        ),
        "cancelar_cita": (
            lambda cita_id: cancelar_cita(paciente_id, cita_id)
        ),
        "mis_citas": lambda: listar_citas_paciente(paciente_id),
        "mis_datos": lambda: obtener_datos_paciente(paciente_id),
        "buscar_conocimiento": buscar_conocimiento,
    }
