import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

# En Azure puedes definir DB_PATH=/home/data/consultorio.db.
# En local, por defecto se crea consultorio.db en la raíz del proyecto.
BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv("DB_PATH", BASE_DIR / "consultorio.db"))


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
