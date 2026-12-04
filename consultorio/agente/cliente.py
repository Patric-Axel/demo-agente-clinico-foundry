import json
import os
from datetime import date

from openai import OpenAI

from consultorio.agente.prompts import SYSTEM_PROMPT
from consultorio.agente.tools import TOOLS, crear_funciones

FOUNDRY_ACCOUNT = os.getenv("FOUNDRY_ACCOUNT")
MODEL = os.getenv("FOUNDRY_MODEL")
API_KEY = os.getenv("API_KEY_FOUNDRY")

_ultima_respuesta_id = None
_cliente = None


def reiniciar_conversacion():
    """Olvida el hilo anterior sin cerrar la sesión del usuario."""
    global _ultima_respuesta_id
    _ultima_respuesta_id = None


def obtener_cliente():
    global _cliente

    if _cliente is None:
        faltantes = [
            nombre
            for nombre, valor in (
                ("FOUNDRY_ACCOUNT", FOUNDRY_ACCOUNT),
                ("FOUNDRY_MODEL", MODEL),
                ("API_KEY_FOUNDRY", API_KEY),
            )
            if not valor
        ]
        if faltantes:
            raise RuntimeError(
                "Faltan variables de entorno: " + ", ".join(faltantes)
            )

        _cliente = OpenAI(
            base_url=f"https://{FOUNDRY_ACCOUNT}.services.ai.azure.com/openai/v1",
            api_key=API_KEY,
        )

    return _cliente


def _ejecutar_herramienta(funciones, nombre, argumentos):
    funcion = funciones.get(nombre)

    if funcion is None:
        return {"success": False, "mensaje": f"Herramienta desconocida: {nombre}"}

    try:
        return funcion(**argumentos)
    except Exception as error:
        return {
            "success": False,
            "mensaje": f"Error al ejecutar {nombre}: {error}",
        }


def preguntar_agente(mensaje_usuario: str, paciente_id: int):
    global _ultima_respuesta_id

    cliente = obtener_cliente()
    funciones = crear_funciones(paciente_id)

    parametros = {
        "model": MODEL,
        "instructions": (
            SYSTEM_PROMPT
            + f"\nFecha de hoy: {date.today().isoformat()}."
        ),
        "input": mensaje_usuario,
        "tools": TOOLS,
    }

    if _ultima_respuesta_id:
        parametros["previous_response_id"] = _ultima_respuesta_id

    respuesta = cliente.responses.create(**parametros)

    # El modelo puede encadenar varias herramientas (por ejemplo:
    # consultar_disponibilidad -> reservar_cita).
    for _ in range(6):
        llamadas = [
            item for item in respuesta.output
            if item.type == "function_call"
        ]

        if not llamadas:
            break

        salidas = []

        for llamada in llamadas:
            try:
                argumentos = (
                    json.loads(llamada.arguments)
                    if llamada.arguments
                    else {}
                )
            except json.JSONDecodeError:
                resultado = {
                    "success": False,
                    "mensaje": "Argumentos inválidos para la herramienta.",
                }
            else:
                resultado = _ejecutar_herramienta(
                    funciones, llamada.name, argumentos
                )

            salidas.append({
                "type": "function_call_output",
                "call_id": llamada.call_id,
                "output": json.dumps(resultado, ensure_ascii=False),
            })

        respuesta = cliente.responses.create(
            model=MODEL,
            previous_response_id=respuesta.id,
            input=salidas,
        )

    _ultima_respuesta_id = respuesta.id

    return respuesta.output_text or "(El modelo no devolvió texto.)"
