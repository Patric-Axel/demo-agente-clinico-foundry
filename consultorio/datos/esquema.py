import sqlite3
from datetime import datetime

from consultorio.datos.conexion import DB_PATH, obtener_conexion
from consultorio.seguridad.passwords import generar_salt, hash_password

# Credenciales de demostración. Cambiar en un entorno real.
RECEPCIONISTA_INICIAL = {
    "dni": "70000001",
    "nombre": "Recepción Central",
    "telefono": "900000000",
    "email": "recepcion@consultorio.pe",
    "password": "recepcion123",
}


# Foto pública de cada doctor dentro de web/estaticos/doctores/.
FOTOS_INICIALES = {
    1: "ana-torres.jpg",
    2: "luis-mendoza.jpg",
    3: "carla-rojas.jpg",
    4: "diego-vargas.jpg",
    5: "maria-flores.jpg",
    6: "jose-ramirez.jpg",
    7: "lucia-castro.jpg",
    8: "pedro-salazar.jpg",
    9: "sofia-herrera.jpg",
    10: "andres-paredes.jpg",
}


DOCTORES_INICIALES = [
    (1, "Ana Torres", "Psicología Clínica", "09:00", "17:00"),
    (2, "Luis Mendoza", "Psicología Infantil", "08:00", "16:00"),
    (3, "Carla Rojas", "Terapia de Pareja", "10:00", "18:00"),
    (4, "Diego Vargas", "Neuropsicología", "09:00", "17:00"),
    (5, "María Flores", "Psicología Clínica", "08:00", "16:00"),
    (6, "José Ramírez", "Psicología Organizacional", "09:00", "17:00"),
    (7, "Lucía Castro", "Psicología Infantil", "10:00", "18:00"),
    (8, "Pedro Salazar", "Terapia Familiar", "08:00", "16:00"),
    (9, "Sofía Herrera", "Neuropsicología", "09:00", "17:00"),
    (10, "Andrés Paredes", "Psicología Clínica", "10:00", "18:00"),
]


def _columnas(conexion, tabla):
    filas = conexion.execute(f"PRAGMA table_info({tabla})")
    return {fila["name"] for fila in filas}


def _asegurar_columna(conexion, tabla, nombre, definicion):
    if nombre not in _columnas(conexion, tabla):
        conexion.execute(f"ALTER TABLE {tabla} ADD COLUMN {definicion}")


def _migrar_esquema(conexion):
    """Añade columnas nuevas a bases creadas por versiones anteriores."""
    _asegurar_columna(
        conexion, "pacientes", "password_hash", "password_hash TEXT"
    )
    _asegurar_columna(
        conexion, "pacientes", "password_salt", "password_salt TEXT"
    )
    _asegurar_columna(conexion, "pacientes", "creado_en", "creado_en TEXT")

    _asegurar_columna(
        conexion,
        "citas",
        "estado",
        "estado TEXT NOT NULL DEFAULT 'confirmado'",
    )
    _asegurar_columna(
        conexion, "citas", "reserva_expira_en", "reserva_expira_en TEXT"
    )
    _asegurar_columna(conexion, "citas", "creado_en", "creado_en TEXT")
    _asegurar_columna(conexion, "doctores", "foto", "foto TEXT")

    try:
        conexion.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_citas_horario_activo
            ON citas (fecha, hora)
            WHERE estado IN ('reservado', 'confirmado')
        """)
    except sqlite3.IntegrityError:
        print(
            "Advertencia: no se pudo crear el índice único de horarios. "
            "Hay citas duplicadas en la base de datos."
        )

    conexion.execute("""
        CREATE INDEX IF NOT EXISTS idx_citas_paciente
        ON citas (paciente_id)
    """)

    conexion.execute("""
        CREATE TABLE IF NOT EXISTS recuperaciones_password (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rol TEXT NOT NULL,
            usuario_id INTEGER NOT NULL,
            email TEXT NOT NULL,
            token_hash TEXT NOT NULL UNIQUE,
            creado_en TEXT NOT NULL,
            expira_en TEXT NOT NULL,
            usado_en TEXT
        )
    """)

    conexion.execute("""
        CREATE INDEX IF NOT EXISTS idx_recuperaciones_usuario
        ON recuperaciones_password (rol, usuario_id)
    """)


def _sembrar_fotos_iniciales(conexion):
    """Asigna la foto del catálogo solo a los doctores que no tienen una.

    Las bases creadas antes de este campo quedan con `foto` nula; este
    relleno idempotente evita que el catálogo arranque sin imágenes y no
    pisa una foto cambiada manualmente.
    """
    for doctor_id, archivo in FOTOS_INICIALES.items():
        conexion.execute("""
            UPDATE doctores
            SET foto = ?
            WHERE id = ?
              AND (foto IS NULL OR TRIM(foto) = '')
        """, (archivo, doctor_id))


def _sembrar_recepcionista(conexion):
    """Crea la cuenta de recepción solo si no existe todavía.

    El seed es idempotente: no sobreescribe contraseñas ni datos editados.
    """
    datos = RECEPCIONISTA_INICIAL

    existente = conexion.execute(
        "SELECT id FROM recepcionistas WHERE dni = ?",
        (datos["dni"],),
    ).fetchone()
    if existente:
        return

    paciente = conexion.execute(
        "SELECT id FROM pacientes WHERE dni = ?",
        (datos["dni"],),
    ).fetchone()
    if paciente:
        print(
            "Advertencia: no se creó la cuenta de recepcionista porque "
            f"el DNI {datos['dni']} ya pertenece a un paciente."
        )
        return

    salt = generar_salt()
    try:
        conexion.execute("""
            INSERT INTO recepcionistas
                (dni, nombre, telefono, email,
                 password_hash, password_salt, creado_en)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            datos["dni"],
            datos["nombre"],
            datos["telefono"],
            datos["email"],
            hash_password(datos["password"], salt),
            salt,
            datetime.now().isoformat(timespec="seconds"),
        ))
    except sqlite3.IntegrityError:
        print(
            "Advertencia: no se pudo crear la cuenta de recepcionista "
            "(el email ya está registrado)."
        )


def inicializar_base_datos():
    """Crea las tablas, migra columnas nuevas e inserta los datos de prueba."""
    with obtener_conexion() as conexion:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS doctores (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL,
                especialidad TEXT NOT NULL,
                hora_inicio TEXT NOT NULL,
                hora_fin TEXT NOT NULL
            )
        """)

        conexion.execute("""
            CREATE TABLE IF NOT EXISTS pacientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dni TEXT UNIQUE NOT NULL,
                nombre TEXT NOT NULL,
                telefono TEXT NOT NULL,
                email TEXT UNIQUE,
                password_hash TEXT,
                password_salt TEXT,
                creado_en TEXT
            )
        """)

        conexion.execute("""
            CREATE TABLE IF NOT EXISTS citas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER NOT NULL,
                doctor_id INTEGER NOT NULL,
                fecha TEXT NOT NULL,
                hora TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'confirmado',
                reserva_expira_en TEXT,
                creado_en TEXT,
                FOREIGN KEY (paciente_id) REFERENCES pacientes(id),
                FOREIGN KEY (doctor_id) REFERENCES doctores(id)
            )
        """)

        conexion.execute("""
            CREATE TABLE IF NOT EXISTS recepcionistas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dni TEXT UNIQUE NOT NULL,
                nombre TEXT NOT NULL,
                telefono TEXT NOT NULL,
                email TEXT UNIQUE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                creado_en TEXT NOT NULL
            )
        """)

        _migrar_esquema(conexion)

        conexion.executemany("""
            INSERT OR IGNORE INTO doctores
                (id, nombre, especialidad, hora_inicio, hora_fin)
            VALUES (?, ?, ?, ?, ?)
        """, DOCTORES_INICIALES)

        _sembrar_fotos_iniciales(conexion)
        _sembrar_recepcionista(conexion)


if __name__ == "__main__":
    inicializar_base_datos()
    with obtener_conexion() as conexion:
        total = conexion.execute(
            "SELECT COUNT(*) FROM doctores"
        ).fetchone()[0]
    print(f"Base de datos lista: {DB_PATH}")
    print(f"Doctores registrados: {total}")
