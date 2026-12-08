from consultorio.dominio import citas
from consultorio.dominio import recepcion as servicio
from consultorio.interfaz.consola import pausar


def _confirmado(texto):
    return str(texto).strip().lower() in ("s", "si", "sí", "y")


def mostrar_pacientes():
    """Imprime el listado de pacientes registrados."""
    resultado = servicio.listar_pacientes()

    print("\n" + "=" * 60)
    print("PACIENTES REGISTRADOS")
    print("=" * 60)

    if not resultado["total"]:
        print("No hay pacientes registrados.")
        return resultado

    for paciente in resultado["pacientes"]:
        print(
            f"ID: {paciente['id']} | "
            f"DNI: {paciente['dni']} | "
            f"Nombre: {paciente['nombre']} | "
            f"Teléfono: {paciente['telefono']} | "
            f"Email: {paciente['email']}"
        )

    print(f"Total: {resultado['total']}")
    return resultado


def mostrar_doctores():
    """Imprime el listado de doctores con su horario y foto."""
    resultado = citas.catalogo_doctores(
        por_pagina=citas.MAXIMO_POR_PAGINA_CATALOGO
    )

    print("\n" + "=" * 60)
    print("DOCTORES REGISTRADOS")
    print("=" * 60)

    if not resultado["total"]:
        print("No hay doctores registrados.")
        return resultado

    for doctor in resultado["doctores"]:
        foto = doctor.get("foto") or "sin foto"
        print(
            f"ID: {doctor['id']} | "
            f"Nombre: {doctor['nombre']} | "
            f"Especialidad: {doctor['especialidad']} | "
            f"Horario: {doctor['hora_inicio']} - {doctor['hora_fin']} | "
            f"Foto: {foto}"
        )

    print(f"Total: {resultado['total']}")
    return resultado


def _pedir_filtros_citas(titulo):
    """Pide los mismos filtros que usa el listado de citas."""
    print(f"\n--- {titulo} (deje vacío para no filtrar) ---")
    return {
        "fecha": input("Fecha (YYYY-MM-DD): ").strip() or None,
        "estado": input(
            "Estado (reservado/confirmado/cancelado/expirado): "
        ).strip()
        or None,
        "doctor_id": input("ID del doctor: ").strip() or None,
        "dni": input("DNI del paciente: ").strip() or None,
    }


def _imprimir_citas(resultado, titulo="CITAS REGISTRADAS"):
    print("\n" + "=" * 60)
    print(titulo)
    print("=" * 60)

    if not resultado["success"]:
        print(f"Error: {resultado['mensaje']}")
        return

    if not resultado["total"]:
        print("No hay citas que coincidan con los filtros.")
        return

    for cita in resultado["citas"]:
        print(
            f"ID Cita: {cita['cita_id']} | "
            f"Paciente: {cita['paciente']} | "
            f"DNI: {cita['dni']} | "
            f"Doctor: {cita['doctor']} | "
            f"Especialidad: {cita['especialidad']} | "
            f"Fecha: {cita['fecha']} | "
            f"Hora: {cita['hora']} | "
            f"Estado: {cita['estado']}"
        )

    print(f"Total: {resultado['total']}")


def mostrar_citas():
    """Pide filtros opcionales e imprime las citas del consultorio."""
    filtros = _pedir_filtros_citas("Buscar citas")
    resultado = servicio.listar_citas(**filtros)
    _imprimir_citas(resultado)
    return resultado


def cancelar_cita():
    """Busca con los mismos filtros del listado y cancela una cita."""
    filtros = _pedir_filtros_citas("Buscar cita a cancelar")
    listado = servicio.listar_citas(**filtros)
    _imprimir_citas(listado, "CITAS PARA CANCELAR")

    if not listado["success"]:
        return listado

    if not listado["total"]:
        return {
            "success": False,
            "mensaje": "No hay citas que coincidan con los filtros.",
        }

    cita_id = input(
        "\nID de la cita a cancelar (vacío para volver): "
    ).strip()

    if not cita_id:
        print("Operación cancelada: no se indicó ninguna cita.")
        return {"success": False, "mensaje": "ID de cita vacío."}

    ids_filtrados = {str(cita["cita_id"]) for cita in listado["citas"]}
    if cita_id not in ids_filtrados:
        print(
            "Error: la cita indicada no está entre los resultados "
            "filtrados."
        )
        return {
            "success": False,
            "mensaje": "La cita no está entre los resultados filtrados.",
        }

    pregunta = f"¿Confirma cancelar la cita {cita_id}? (s/n): "
    if not _confirmado(input(pregunta)):
        print("Operación cancelada: la cita no se canceló.")
        return {
            "success": False,
            "mensaje": "La recepcionista no confirmó la cancelación.",
        }

    resultado = servicio.cancelar_cita_recepcionista(cita_id)

    if not resultado["success"]:
        print(f"Error: {resultado['mensaje']}")
        return resultado

    print("Cita cancelada correctamente.")
    print(
        f"Paciente: {resultado['paciente']} | "
        f"DNI: {resultado['dni']} | "
        f"Doctor: {resultado['doctor']} | "
        f"Fecha: {resultado['fecha']} | "
        f"Hora: {resultado['hora']}"
    )
    return resultado


def registrar_doctor():
    """Pide los datos de un doctor nuevo y lo registra."""
    print("\n--- Registrar doctor ---")
    nombre = input("Nombre del doctor: ").strip()
    especialidad = input("Especialidad: ").strip()
    hora_inicio = input("Hora de inicio (HH:MM): ").strip()
    hora_fin = input("Hora de fin (HH:MM): ").strip()
    foto = input(
        "Foto (opcional, archivo en estaticos/doctores/): "
    ).strip() or None

    resultado = servicio.registrar_doctor(
        nombre, especialidad, hora_inicio, hora_fin, foto=foto
    )

    if not resultado["success"]:
        print(f"Error: {resultado['mensaje']}")
        return resultado

    doctor = resultado["doctor"]
    print("Doctor registrado correctamente.")
    print(
        f"ID: {doctor['id']} | "
        f"Nombre: {doctor['nombre']} | "
        f"Especialidad: {doctor['especialidad']} | "
        f"Horario: {doctor['hora_inicio']} - {doctor['hora_fin']} | "
        f"Foto: {doctor.get('foto') or 'sin foto'}"
    )
    return resultado


def actualizar_doctor():
    """Pide el doctor y los campos a cambiar; vacío conserva el valor."""
    mostrar_doctores()

    doctor_id = input("\nID del doctor a actualizar: ").strip()
    if not doctor_id:
        print("Error: debe indicar el ID del doctor.")
        return {"success": False, "mensaje": "ID de doctor vacío."}

    doctores = citas.catalogo_doctores(
        por_pagina=citas.MAXIMO_POR_PAGINA_CATALOGO
    )["doctores"]
    doctor = next(
        (item for item in doctores if str(item["id"]) == doctor_id), None
    )

    if doctor is None:
        print("Error: Doctor no encontrado.")
        return {"success": False, "mensaje": "Doctor no encontrado."}

    print("\nDeje vacío para conservar el valor actual.")
    nombre = input(f"Nombre [{doctor['nombre']}]: ").strip() or None
    especialidad = (
        input(f"Especialidad [{doctor['especialidad']}]: ").strip() or None
    )
    hora_inicio = (
        input(f"Hora de inicio [{doctor['hora_inicio']}]: ").strip() or None
    )
    hora_fin = input(f"Hora de fin [{doctor['hora_fin']}]: ").strip() or None
    foto_actual = doctor.get("foto") or "sin foto"
    foto = input(
        f"Foto [{foto_actual}] (escribe - para quitarla): "
    ).strip()
    if foto == "-":
        foto = ""
    else:
        foto = foto or None

    resultado = servicio.actualizar_doctor(
        doctor_id,
        nombre=nombre,
        especialidad=especialidad,
        hora_inicio=hora_inicio,
        hora_fin=hora_fin,
        foto=foto,
    )

    if not resultado["success"]:
        print(f"Error: {resultado['mensaje']}")
        return resultado

    actualizado = resultado["doctor"]
    print("Doctor actualizado correctamente.")
    print(
        f"ID: {actualizado['id']} | "
        f"Nombre: {actualizado['nombre']} | "
        f"Especialidad: {actualizado['especialidad']} | "
        f"Horario: {actualizado['hora_inicio']} - "
        f"{actualizado['hora_fin']} | "
        f"Foto: {actualizado.get('foto') or 'sin foto'}"
    )
    return resultado


def menu_recepcionista(usuario):
    """Menú de administración para la recepcionista (sin chat)."""
    while True:
        print("\n" + "=" * 60)
        print(f"RECEPCIÓN - {usuario['nombre']}")
        print("=" * 60)
        print("1) Listar pacientes")
        print("2) Listar doctores")
        print("3) Listar citas")
        print("4) Cancelar cita")
        print("5) Registrar doctor")
        print("6) Actualizar doctor")
        print("7) Cerrar sesión")

        opcion = input("Opción: ").strip()

        if opcion == "1":
            mostrar_pacientes()
            pausar()
        elif opcion == "2":
            mostrar_doctores()
            pausar()
        elif opcion == "3":
            mostrar_citas()
            pausar()
        elif opcion == "4":
            cancelar_cita()
            pausar()
        elif opcion == "5":
            registrar_doctor()
            pausar()
        elif opcion == "6":
            actualizar_doctor()
            pausar()
        elif opcion == "7":
            print("Sesión cerrada. Hasta luego.\n")
            return
        else:
            print("Opción inválida. Intente de nuevo.")
