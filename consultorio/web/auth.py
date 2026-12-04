import secrets

from flask import Blueprint, redirect, render_template, request, session, url_for

from consultorio.autenticacion.servicio import autenticar, registrar_usuario
from consultorio.web.sesion import usuario_actual

bp_auth = Blueprint("auth", __name__)


def _iniciar_sesion(usuario):
    """Guarda al usuario y prepara una sesión limpia para su rol."""
    session.clear()
    session["usuario"] = {
        "id": usuario["id"],
        "dni": usuario["dni"],
        "nombre": usuario["nombre"],
        "telefono": usuario.get("telefono"),
        "email": usuario.get("email"),
        "rol": usuario["rol"],
    }
    session["_csrf_token"] = secrets.token_urlsafe(32)


def _destino_por_rol(usuario):
    if usuario.get("rol") == "recepcionista":
        return redirect(url_for("recepcion.panel"))
    return redirect(url_for("paciente.chat"))


@bp_auth.route("/")
def inicio():
    usuario = usuario_actual()
    if not usuario:
        return redirect(url_for("auth.login"))
    return _destino_por_rol(usuario)


@bp_auth.route("/login", methods=["GET", "POST"])
def login():
    usuario = usuario_actual()
    if usuario:
        return _destino_por_rol(usuario)

    if request.method == "GET":
        return render_template("login.html", error=None, dni="")

    dni = (request.form.get("dni") or "").strip()
    password = request.form.get("password") or ""

    resultado = autenticar(dni, password)
    if not resultado["success"]:
        return render_template(
            "login.html", error=resultado["mensaje"], dni=dni
        ), 401

    _iniciar_sesion(resultado["usuario"])
    return _destino_por_rol(resultado["usuario"])


@bp_auth.route("/registro", methods=["GET", "POST"])
def registro():
    usuario = usuario_actual()
    if usuario:
        return _destino_por_rol(usuario)

    if request.method == "GET":
        return render_template("registro.html", error=None, datos={})

    datos = {
        "dni": (request.form.get("dni") or "").strip(),
        "nombre": (request.form.get("nombre") or "").strip(),
        "telefono": (request.form.get("telefono") or "").strip(),
        "email": (request.form.get("email") or "").strip(),
    }
    password = request.form.get("password") or ""
    confirmacion = request.form.get("confirmacion") or ""

    if password != confirmacion:
        return render_template(
            "registro.html",
            error="Las contraseñas no coinciden.",
            datos=datos,
        ), 400

    resultado = registrar_usuario(
        datos["dni"],
        datos["nombre"],
        datos["telefono"],
        datos["email"],
        password,
    )

    if not resultado["success"]:
        return render_template(
            "registro.html", error=resultado["mensaje"], datos=datos
        ), 400

    _iniciar_sesion(resultado["usuario"])
    return _destino_por_rol(resultado["usuario"])


@bp_auth.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
