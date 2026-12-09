import json
import os
from datetime import date

from openai import OpenAI

from consultorio.agente.prompts import SYSTEM_PROMPT
from consultorio.agente.tools import TOOLS, crear_funciones

FOUNDRY_ACCOUNT = os.getenv("FOUNDRY_ACCOUNT")
MODEL = os.getenv("FOUNDRY_MODEL")
API_KEY = os.getenv("API_KEY_FOUNDRY")

_cliente = None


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
        return {
            "success": False,
            "mensaje": f"Herramienta desconocida: {nombre}",
        }

    try:
        return funcion(**argumentos)
    except Exception as error:
        return {
            "success": False,
            "mensaje": f"Error al ejecutar {nombre}: {error}",
        }


class Conversacion:
    """Hilo de conversación independiente.

    Cada usuario (consola o sesión web) mantiene su propio
    ``ultima_respuesta_id`` para que el modelo recuerde solo su contexto.
    """

    def __init__(self, ultima_respuesta_id=None):
        self.ultima_respuesta_id = ultima_respuesta_id

    def reiniciar(self):
        """Olvida el hilo anterior sin cerrar la sesión del usuario."""
        self.ultima_respuesta_id = None

    def preguntar(self, mensaje_usuario: str, paciente_id: int):
        cliente = obtener_cliente()
        funciones = crear_funciones(paciente_id)
        instrucciones = (
            SYSTEM_PROMPT
            + f"\nFecha de hoy: {date.today().isoformat()}."
        )

        parametros = {
            "model": MODEL,
            "instructions": instrucciones,
            "input": mensaje_usuario,
            "tools": TOOLS,
        }

        if self.ultima_respuesta_id:
            parametros["previous_response_id"] = self.ultima_respuesta_id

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
                    if not isinstance(argumentos, dict):
                        resultado = {
                            "success": False,
                            "mensaje": (
                                "Los argumentos de la herramienta deben ser "
                                "un objeto JSON."
                            ),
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

            # Las herramientas e instrucciones son parámetros por petición:
            # hay que reenviarlos en cada ronda para poder encadenar tools.
            respuesta = cliente.responses.create(
                model=MODEL,
                instructions=instrucciones,
                tools=TOOLS,
                previous_response_id=respuesta.id,
                input=salidas,
            )

        self.ultima_respuesta_id = respuesta.id

        return respuesta.output_text or "(El modelo no devolvió texto.)"


_conversacion_consola = Conversacion()


def reiniciar_conversacion():
    """Reinicia el hilo de la consola (compatibilidad con la interfaz)."""
    _conversacion_consola.reiniciar()


def preguntar_agente(mensaje_usuario: str, paciente_id: int):
    """Envía un mensaje usando el hilo global de la consola."""
    return _conversacion_consola.preguntar(mensaje_usuario, paciente_id)
