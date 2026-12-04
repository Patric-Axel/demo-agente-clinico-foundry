import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

# En Azure puedes definir DB_PATH=/home/data/consultorio.db.
# En local, por defecto se crea consultorio.db en la raíz del proyecto.
BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv("DB_PATH", BASE_DIR / "consultorio.db"))

MODOS_JOURNAL = ("wal", "delete", "truncate", "persist", "memory", "off")


def _configurar_conexion(conexion):
    """Activa claves foráneas, espera bloqueos y elige el journal de SQLite."""
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    conexion.execute("PRAGMA busy_timeout = 5000")

    modo = os.getenv("SQLITE_JOURNAL", "wal").strip().lower()
    if modo in MODOS_JOURNAL:
        try:
            conexion.execute(f"PRAGMA journal_mode = {modo}")
        except sqlite3.OperationalError:
            # Algunos sistemas de archivos (por ejemplo Azure Files) no
            # soportan WAL; SQLite seguirá usando el journal por defecto.
            pass


@contextmanager
def obtener_conexion():
    """Abre SQLite, hace commit/rollback y cierra la conexión al salir."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conexion = sqlite3.connect(DB_PATH)
    _configurar_conexion(conexion)
    try:
        yield conexion
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
