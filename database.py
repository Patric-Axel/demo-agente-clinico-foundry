import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

# En Azure puedes definir DB_PATH=/home/data/consultorio.db.
# En local, por defecto se crea consultorio.db junto a este archivo.
DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).with_name("consultorio.db")))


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


@contextmanager
def obtener_conexion():
    """Abre SQLite, hace commit/rollback y cierra la conexión al salir."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conexion = sqlite3.connect(DB_PATH)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    try:
        yield conexion
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


def _columnas(conexion, tabla):
    return {fila["name"] for fila in conexion.execute(f"PRAGMA table_info({tabla})")}


def _asegurar_columna(conexion, tabla, nombre, definicion):
    if nombre not in _columnas(conexion, tabla):
        conexion.execute(f"ALTER TABLE {tabla} ADD COLUMN {definicion}")


def _migrar_esquema(conexion):
    """Añade columnas nuevas a bases creadas por versiones anteriores."""
    _asegurar_columna(conexion, "pacientes", "password_hash", "password_hash TEXT")
    _asegurar_columna(conexion, "pacientes", "password_salt", "password_salt TEXT")
    _asegurar_columna(conexion, "pacientes", "creado_en", "creado_en TEXT")

    _asegurar_columna(conexion, "citas", "estado", "estado TEXT NOT NULL DEFAULT 'confirmado'")
    _asegurar_columna(conexion, "citas", "reserva_expira_en", "reserva_expira_en TEXT")
    _asegurar_columna(conexion, "citas", "creado_en", "creado_en TEXT")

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

        _migrar_esquema(conexion)

        conexion.executemany("""
            INSERT OR IGNORE INTO doctores
                (id, nombre, especialidad, hora_inicio, hora_fin)
            VALUES (?, ?, ?, ?, ?)
        """, DOCTORES_INICIALES)


if __name__ == "__main__":
    inicializar_base_datos()
    with obtener_conexion() as conexion:
        total = conexion.execute(
            "SELECT COUNT(*) FROM doctores"
        ).fetchone()[0]
    print(f"Base de datos lista: {DB_PATH}")
    print(f"Doctores registrados: {total}")
