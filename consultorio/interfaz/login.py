import os
from getpass import getpass

from consultorio.autenticacion.recuperacion import (
    restablecer_password,
    solicitar_recuperacion,
    validar_token,
)
from consultorio.autenticacion.servicio import autenticar, registrar_usuario

URL_POR_DEFECTO = "http://127.0.0.1:5000"


def _base_url():
    configurada = (os.getenv("PUBLIC_BASE_URL") or URL_POR_DEFECTO).strip()
    return configurada.rstrip("/")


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


def recuperar_password():
    """Solicita el enlace y permite fijar la nueva contraseña en consola."""
    print("\n--- Recuperar contraseña ---")
    dni = input("DNI: ").strip()
    email = input("Correo registrado: ").strip()

    resultado = solicitar_recuperacion(dni, email, _base_url())
    print(resultado["mensaje"])

    if resultado["enlace_demo"]:
        print("\nModo demo: abre este enlace en el navegador:")
        print(resultado["enlace_demo"])
        print(
            "También puedes pegar el token de ese enlace aquí para "
            "restablecer la contraseña en la consola."
        )

    token = input("Token del enlace (Enter para volver al menú): ").strip()
    if not token:
        return

    validacion = validar_token(token)
    if not validacion["valido"]:
        print("Error: el enlace no es válido o ya expiró.")
        return

    password = getpass("Nueva contraseña (mínimo 8 caracteres): ")
    confirmacion = getpass("Repite la contraseña: ")
    if password != confirmacion:
        print("Error: las contraseñas no coinciden.")
        return

    resultado = restablecer_password(token, password)
    if resultado["success"]:
        print("Contraseña actualizada. Ya puedes iniciar sesión.")
    else:
        print(f"Error: {resultado['mensaje']}")


def menu_sesion():
    while True:
        print("1) Iniciar sesión (paciente o recepcionista)")
        print("2) Registrarse (paciente)")
        print("3) Recuperar contraseña")
        print("4) Salir")

        opcion = input("Opción: ").strip()

        if opcion == "1":
            usuario = iniciar_sesion()
        elif opcion == "2":
            usuario = registrarse()
        elif opcion == "3":
            recuperar_password()
            usuario = None
        elif opcion == "4":
            return None
        else:
            print("Opción inválida.\n")
            continue

        if usuario:
            return usuario

        print()
