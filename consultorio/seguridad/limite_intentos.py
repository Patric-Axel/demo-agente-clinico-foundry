"""Límite de intentos de login en memoria.

Protección básica para la demo: el estado vive en el proceso y se pierde al
reiniciar. En producción conviene un almacén compartido (Redis) o
Flask-Limiter para que el límite se aplique entre todos los workers.
"""

import threading
import time
from collections import defaultdict, deque

MAX_INTENTOS = 5
VENTANA_SEGUNDOS = 15 * 60
BLOQUEO_SEGUNDOS = 15 * 60

_candado = threading.Lock()
_intentos = defaultdict(deque)
_bloqueos = {}


def _podar(cola, ahora):
    while cola and ahora - cola[0] > VENTANA_SEGUNDOS:
        cola.popleft()


def permitido(clave):
    """Indica si la clave puede intentar un login más."""
    ahora = time.monotonic()
    with _candado:
        fin = _bloqueos.get(clave)
        if fin is not None:
            if fin > ahora:
                return False
            _bloqueos.pop(clave, None)

        cola = _intentos.get(clave)
        if not cola:
            return True
        _podar(cola, ahora)
        return len(cola) < MAX_INTENTOS


def registrar_fallo(clave):
    """Suma un intento fallido y bloquea la clave al llegar al límite."""
    ahora = time.monotonic()
    with _candado:
        cola = _intentos[clave]
        _podar(cola, ahora)
        cola.append(ahora)
        if len(cola) >= MAX_INTENTOS:
            _bloqueos[clave] = ahora + BLOQUEO_SEGUNDOS
            cola.clear()


def registrar_exito(clave):
    """Limpia el historial de una clave tras un login correcto."""
    with _candado:
        _intentos.pop(clave, None)
        _bloqueos.pop(clave, None)


def reiniciar():
    """Vacía el estado; se usa en las pruebas."""
    with _candado:
        _intentos.clear()
        _bloqueos.clear()
