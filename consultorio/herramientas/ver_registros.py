from consultorio.datos.conexion import obtener_conexion


def main():
    with obtener_conexion() as conexion:

        print("\n" + "=" * 50)
        print("PACIENTES REGISTRADOS")
        print("=" * 50)

        pacientes = conexion.execute("""
            SELECT *
            FROM pacientes
            ORDER BY id
        """).fetchall()

        if not pacientes:
            print("No hay pacientes registrados.")
        else:
            for paciente in pacientes:
                print(
                    f"ID: {paciente['id']} | "
                    f"DNI: {paciente['dni']} | "
                    f"Nombre: {paciente['nombre']} | "
                    f"Teléfono: {paciente['telefono']} | "
                    f"Email: {paciente['email']} | "
                    f"Cuenta: "
                    f"{'activa' if paciente['password_hash'] else 'sin clave'}"
                )

        print("\n" + "=" * 50)
        print("RECEPCIONISTAS")
        print("=" * 50)

        recepcionistas = conexion.execute("""
            SELECT id, dni, nombre, telefono, email
            FROM recepcionistas
            ORDER BY id
        """).fetchall()

        if not recepcionistas:
            print("No hay recepcionistas registradas.")
        else:
            for recepcionista in recepcionistas:
                print(
                    f"ID: {recepcionista['id']} | "
                    f"DNI: {recepcionista['dni']} | "
                    f"Nombre: {recepcionista['nombre']} | "
                    f"Teléfono: {recepcionista['telefono']} | "
                    f"Email: {recepcionista['email']}"
                )

        print("\n" + "=" * 50)
        print("CITAS REGISTRADAS")
        print("=" * 50)

        citas = conexion.execute("""
            SELECT
                c.id,
                p.dni,
                p.nombre AS paciente,
                d.nombre AS doctor,
                d.especialidad,
                c.fecha,
                c.hora,
                c.estado,
                c.reserva_expira_en
            FROM citas c
            INNER JOIN pacientes p
                ON c.paciente_id = p.id
            INNER JOIN doctores d
                ON c.doctor_id = d.id
            ORDER BY c.fecha, c.hora, c.id
        """).fetchall()

        if not citas:
            print("No hay citas registradas.")
        else:
            for cita in citas:
                extra = ""
                if cita["estado"] == "reservado":
                    extra = f" | Expira: {cita['reserva_expira_en']}"

                print(
                    f"ID Cita: {cita['id']} | "
                    f"Paciente: {cita['paciente']} | "
                    f"DNI: {cita['dni']} | "
                    f"Doctor: {cita['doctor']} | "
                    f"Especialidad: {cita['especialidad']} | "
                    f"Fecha: {cita['fecha']} | "
                    f"Hora: {cita['hora']} | "
                    f"Estado: {cita['estado']}{extra}"
                )


if __name__ == "__main__":
    main()
