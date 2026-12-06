import os
import secrets
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from consultorio.autenticacion.recuperacion import (
    restablecer_password,
    solicitar_recuperacion,
    ttl_minutos,
    validar_token,
)
from consultorio.autenticacion.servicio import autenticar, registrar_usuario
from consultorio.seguridad import limite_intentos
from consultorio.web.sesion import usuario_actual

bp_auth = Blueprint("auth", __name__)


def _host_es_local(host):
    """Comprueba si el host de la petición es de desarrollo local."""
    nombre = (urlsplit(f"//{host or ''}").hostname or "").strip().lower()
    return nombre in ("localhost", "127.0.0.1", "::1")


def _base_url():
    """URL pública para armar el enlace de recuperación.

    En desarrollo local se acepta el Host de la petición; en cualquier otro
    caso se exige ``PUBLIC_BASE_URL`` para no confiar en la cabecera Host.
    """
    configurada = (os.getenv("PUBLIC_BASE_URL") or "").strip()
    if configurada:
        return configurada.rstrip("/")
    if _host_es_local(request.host):
        return request.url_root.rstrip("/")

    current_app.logger.error(
        "PUBLIC_BASE_URL no está definida; se rechazó el enlace de "
        "recuperación para el host %s",
        request.host,
    )
    raise RuntimeError("PUBLIC_BASE_URL no está definida.")


def _clave_intentos(dni):
    ip = request.remote_addr or "desconocida"
    return f"{ip}|{(dni or '').strip().lower()}"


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
        return render_template(
            "login.html",
            error=None,
            dni="",
            recuperado=request.args.get("recuperado") == "1",
        )

    dni = (request.form.get("dni") or "").strip()
    password = request.form.get("password") or ""

    clave = _clave_intentos(dni)
    if not limite_intentos.permitido(clave):
        return render_template(
            "login.html",
            error=(
                "Demasiados intentos fallidos. Espera unos minutos y "
                "vuelve a intentarlo."
            ),
            dni=dni,
        ), 429, {
            "Retry-After": str(limite_intentos.BLOQUEO_SEGUNDOS),
        }

    resultado = autenticar(dni, password)
    if not resultado["success"]:
        limite_intentos.registrar_fallo(clave)
        return render_template(
            "login.html", error=resultado["mensaje"], dni=dni
        ), 401

    limite_intentos.registrar_exito(clave)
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


@bp_auth.route("/recuperar", methods=["GET", "POST"])
def recuperar():
    usuario = usuario_actual()
    if usuario:
        return _destino_por_rol(usuario)

    if request.method == "GET":
        return render_template(
            "recuperar.html",
            dni="",
            email="",
            mensaje=None,
            enlace_demo=None,
            error=None,
            ttl_minutos=ttl_minutos(),
        )

    dni = (request.form.get("dni") or "").strip()
    email = (request.form.get("email") or "").strip()

    try:
        base_url = _base_url()
    except RuntimeError:
        return render_template(
            "recuperar.html",
            dni=dni,
            email=email,
            mensaje=None,
            enlace_demo=None,
            error=(
                "La recuperación por correo no está disponible en este "
                "momento. Contacta a recepción."
            ),
            ttl_minutos=ttl_minutos(),
        ), 503

    resultado = solicitar_recuperacion(dni, email, base_url)

    return render_template(
        "recuperar.html",
        dni=dni,
        email=email,
        mensaje=resultado["mensaje"],
        enlace_demo=resultado["enlace_demo"],
        error=None,
        ttl_minutos=ttl_minutos(),
    )


@bp_auth.route("/recuperar/<token>", methods=["GET", "POST"])
def restablecer(token):
    validacion = validar_token(token)
    if not validacion["valido"]:
        return render_template(
            "restablecer.html",
            token=token,
            valido=False,
            nombre=None,
            error=None,
        ), 400

    if request.method == "GET":
        return render_template(
            "restablecer.html",
            token=token,
            valido=True,
            nombre=validacion["nombre"],
            error=None,
        )

    password = request.form.get("password") or ""
    confirmacion = request.form.get("confirmacion") or ""

    if password != confirmacion:
        return render_template(
            "restablecer.html",
            token=token,
            valido=True,
            nombre=validacion["nombre"],
            error="Las contraseñas no coinciden.",
        ), 400

    resultado = restablecer_password(token, password)
    if not resultado["success"]:
        return render_template(
            "restablecer.html",
            token=token,
            valido=validar_token(token)["valido"],
            nombre=None,
            error=resultado["mensaje"],
        ), 400

    # Revoca la sesión local de este dispositivo tras el cambio.
    session.clear()
    return redirect(url_for("auth.login", recuperado=1))


@bp_auth.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
