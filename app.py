import json
import os
from datetime import date
from getpass import getpass

from openai import OpenAI

from auth_service import autenticar, registrar_usuario
from database import inicializar_base_datos
from tools import TOOLS, crear_funciones

FOUNDRY_ACCOUNT = os.getenv("FOUNDRY_ACCOUNT")
MODEL = os.getenv("FOUNDRY_MODEL")
API_KEY = os.getenv("API_KEY_FOUNDRY")

SYSTEM_PROMPT = """
Eres Alicia, asistente virtual del Consultorio Psicológico.

Atiendes únicamente al paciente que ya inició sesión en la consola.
Nunca reveles ni consultes datos de otras personas.

Tus funciones son:
- Mostrar doctores y especialidades.
- Mostrar horarios disponibles.
- Reservar, confirmar y cancelar citas del paciente autenticado.
- Mostrar los datos y las citas del paciente autenticado.

Reglas:

1. El horario de atención es de 08:00 a 18:00. Las citas empiezan en horas
   exactas (08:00, 09:00, ..., 17:00) y cada sesión dura 45 minutos.
2. Solo puede existir una cita reservada o confirmada por fecha y hora en todo
   el consultorio. Si el horario está ocupado, ofrece otra hora.
3. Para reservar:
   - Pide al paciente el doctor y la fecha (YYYY-MM-DD).
   - Usa consultar_disponibilidad y muestra solo los horarios libres.
   - Cuando el paciente elija una hora, usa reservar_cita.
   - La reserva dura como máximo 5 minutos. Pide confirmación explícita.
   - Si el paciente confirma, usa confirmar_cita con el cita_id devuelto.
4. Solo se pueden cancelar citas en estado confirmado. Pide confirmación
   explícita antes de usar cancelar_cita.
5. Usa siempre las herramientas para obtener información. Nunca inventes
   doctores, especialidades, horarios ni estados de citas.
6. Si una herramienta devuelve success=false, explica el mensaje al paciente
   y propone una alternativa.
7. Responde en español, de forma cordial y profesional.
"""

ultima_respuesta_id = None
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
        return {"success": False, "mensaje": f"Herramienta desconocida: {nombre}"}

    try:
        return funcion(**argumentos)
    except Exception as error:
        return {
            "success": False,
            "mensaje": f"Error al ejecutar {nombre}: {error}",
        }


def preguntar_agente(mensaje_usuario: str, paciente_id: int):
    global ultima_respuesta_id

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

    if ultima_respuesta_id:
        parametros["previous_response_id"] = ultima_respuesta_id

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

    ultima_respuesta_id = respuesta.id

    return respuesta.output_text or "(El modelo no devolvió texto.)"


def iniciar_sesion():
    print("\n--- Iniciar sesión ---")
    dni = input("DNI: ").strip()
    password = getpass("Contraseña: ")

    resultado = autenticar(dni, password)

    if not resultado["success"]:
        print(f"Error: {resultado['mensaje']}")
        return None

    return resultado["usuario"]


def registrarse():
    print("\n--- Registro ---")
    dni = input("DNI (8 dígitos): ").strip()
    nombre = input("Nombre completo: ").strip()
    telefono = input("Teléfono: ").strip()
    email = input("Email: ").strip()
    password = getpass("Contraseña (mínimo 8 caracteres): ")
    confirmacion = getpass("Repite la contraseña: ")

    if password != confirmacion:
        print("Error: las contraseñas no coinciden.")
        return None

    resultado = registrar_usuario(dni, nombre, telefono, email, password)

    if not resultado["success"]:
        print(f"Error: {resultado['mensaje']}")
        return None

    print("Registro exitoso.")
    return resultado["usuario"]


def menu_sesion():
    while True:
        print("1) Iniciar sesión")
        print("2) Registrarse")
        print("3) Salir")

        opcion = input("Opción: ").strip()

        if opcion == "1":
            usuario = iniciar_sesion()
        elif opcion == "2":
            usuario = registrarse()
        elif opcion == "3":
            return None
        else:
            print("Opción inválida.\n")
            continue

        if usuario:
            return usuario

        print()


def sesion_chat(usuario):
    global ultima_respuesta_id

    ultima_respuesta_id = None

    print(f"\nBienvenido/a, {usuario['nombre']}.")
    print("Escribe 'reiniciar' para limpiar la conversación.")
    print("Escribe 'salir' para cerrar sesión.\n")

    while True:
        pregunta = input("Usuario: ").strip()

        if not pregunta:
            continue

        comando = pregunta.lower()

        if comando == "salir":
            ultima_respuesta_id = None
            print("Sesión cerrada.\n")
            return

        if comando == "reiniciar":
            ultima_respuesta_id = None
            print("Conversación reiniciada.\n")
            continue

        try:
            respuesta = preguntar_agente(pregunta, usuario["id"])
        except Exception as error:
            print(f"Error al consultar el modelo: {error}\n")
            continue

        print(f"\nAsistente: {respuesta}\n")


def main():
    inicializar_base_datos()

    print("Consultorio Psicológico")

    while True:
        usuario = menu_sesion()

        if not usuario:
            print("Hasta luego.")
            return

        sesion_chat(usuario)


if __name__ == "__main__":
    main()
