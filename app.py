from consultorio.datos.esquema import inicializar_base_datos
from consultorio.interfaz.admin import menu_recepcionista
from consultorio.interfaz.chat import sesion_chat
from consultorio.interfaz.login import menu_sesion


def main():
    inicializar_base_datos()

    print("Consultorio Psicológico")

    while True:
        usuario = menu_sesion()

        if not usuario:
            print("Hasta luego.")
            return

        if usuario.get("rol") == "recepcionista":
            menu_recepcionista(usuario)
        else:
            sesion_chat(usuario)


if __name__ == "__main__":
    main()
