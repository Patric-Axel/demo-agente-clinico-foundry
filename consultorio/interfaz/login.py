from getpass import getpass

from consultorio.autenticacion.servicio import autenticar, registrar_usuario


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
    print("\n--- Registro de paciente ---")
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
        print("1) Iniciar sesión (paciente o recepcionista)")
        print("2) Registrarse (paciente)")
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
