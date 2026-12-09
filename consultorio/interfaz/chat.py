from consultorio.agente.cliente import preguntar_agente, reiniciar_conversacion


def sesion_chat(usuario):
    reiniciar_conversacion()

    print(f"\nBienvenido/a, {usuario['nombre']}.")
    print("Escribe 'reiniciar' para limpiar la conversación.")
    print("Escribe 'salir' para cerrar sesión.\n")

    while True:
        pregunta = input("Usuario: ").strip()

        if not pregunta:
            continue

        comando = pregunta.lower()

        if comando == "salir":
            reiniciar_conversacion()
            print("Sesión cerrada.\n")
            return

        if comando == "reiniciar":
            reiniciar_conversacion()
            print("Conversación reiniciada.\n")
            continue

        try:
            respuesta = preguntar_agente(pregunta, usuario["id"])
        except Exception as error:
            print(f"Error al consultar el modelo: {error}\n")
            continue

        print(f"\nAsistente: {respuesta}\n")
