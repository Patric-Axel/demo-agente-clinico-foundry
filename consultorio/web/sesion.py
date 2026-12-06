import secrets
from functools import wraps

from flask import jsonify, redirect, render_template, request, session, url_for


def usuario_actual():
    """Devuelve el diccionario del usuario autenticado o ``None``."""
    return session.get("usuario")


def csrf_token():
    """Devuelve (y crea si hace falta) el token CSRF de la sesión."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def csrf_valido():
    esperado = session.get("_csrf_token")
    recibido = (
        request.headers.get("X-CSRF-Token")
        or request.form.get("csrf_token")
        or ""
    )
    if not esperado or not recibido:
        return False
    return secrets.compare_digest(str(esperado), str(recibido))


def _es_api():
    return request.path.startswith("/api/")


def requiere_login(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if not usuario_actual():
            if _es_api():
                return jsonify({
                    "success": False,
                    "mensaje": "Tu sesión expiró. Vuelve a iniciar sesión.",
                }), 401
            return redirect(url_for("auth.login"))
        return vista(*args, **kwargs)

    return envoltura


def requiere_rol(rol):
    def decorador(vista):
        @wraps(vista)
        def envoltura(*args, **kwargs):
            usuario = usuario_actual()
            if not usuario:
                if _es_api():
                    return jsonify({
                        "success": False,
                        "mensaje": (
                            "Tu sesión expiró. Vuelve a iniciar sesión."
                        ),
                    }), 401
                return redirect(url_for("auth.login"))

            if usuario.get("rol") != rol:
                if _es_api():
                    return jsonify({
                        "success": False,
                        "mensaje": "No tienes permisos para esta acción.",
                    }), 403
                return render_template(
                    "error.html",
                    codigo=403,
                    titulo="Acceso restringido",
                    mensaje=(
                        "Tu cuenta no tiene permisos para entrar a esta "
                        "sección del consultorio."
                    ),
                ), 403

            return vista(*args, **kwargs)

        return envoltura

    return decorador
