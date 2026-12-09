import hashlib
import hmac
import os

ITERACIONES_PBKDF2 = 200_000


def generar_salt():
    """Genera un salt aleatorio en hexadecimal para un usuario."""
    return os.urandom(16).hex()


def hash_password(password, salt_hex):
    """Calcula PBKDF2-SHA256 para una contraseña y su salt."""
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        ITERACIONES_PBKDF2,
    ).hex()


def verificar_password(password, salt_hex, hash_hex):
    """Compara una contraseña con su hash guardado en tiempo constante."""
    if not salt_hex or not hash_hex:
        return False
    calculado = hash_password(password, salt_hex)
    return hmac.compare_digest(calculado, hash_hex)
