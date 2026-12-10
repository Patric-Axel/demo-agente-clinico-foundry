import os
import secrets
import time

from flask import Flask, g, jsonify, render_template, request

from consultorio import telemetria
from consultorio.datos.conexion import obtener_conexion
from consultorio.datos.esquema import inicializar_base_datos
from consultorio.web.sesion import csrf_token, csrf_valido, usuario_actual


def _es_produccion():
    """Indica si el despliegue se declara como producción."""
    entorno = (os.getenv("ENVIRONMENT") or "").strip().lower()
    return entorno in ("production", "prod")


def crear_app(config=None):
    """Crea la aplicación Flask del consultorio."""
    app = Flask(
        __name__,
        template_folder="plantillas",
        static_folder="estaticos",
        static_url_path="/estaticos",
    )

    secreto = os.getenv("SECRET_KEY")
    secreto_efimero = not secreto
    if secreto_efimero:
        secreto = secrets.token_hex(32)

    app.config.update(
        SECRET_KEY=secreto,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("HTTPS", "").strip().lower()
        in ("1", "true", "si", "sí"),
        MAX_CONTENT_LENGTH=1_000_000,
        CSRF_ENABLED=True,
    )

    if config:
        app.config.update(config)

    # En producción el enlace de recuperación no puede depender del Host de
    # la petición: se exige una URL pública configurada.
    if (
        _es_produccion()
        and not app.config.get("TESTING")
        and not (os.getenv("PUBLIC_BASE_URL") or "").strip()
    ):
        raise RuntimeError(
            "ENVIRONMENT=production requiere PUBLIC_BASE_URL para generar "
            "los enlaces de recuperación de contraseña."
        )

    if (
        secreto_efimero
        and not app.config.get("TESTING")
        and app.config.get("SECRET_KEY") == secreto
    ):
        print(
            "Advertencia: no se definió SECRET_KEY. Las sesiones se "
            "invalidarán al reiniciar el servidor."
        )

    inicializar_base_datos()

    @app.get("/health")
    def _salud():
        """Comprobación de salud para App Service (sin login)."""
        try:
            with obtener_conexion() as conexion:
                conexion.execute("SELECT 1").fetchone()
        except Exception:
            app.logger.exception("Falló la comprobación de salud")
            return jsonify({"status": "error"}), 503
        return jsonify({"status": "ok"})

    @app.context_processor
    def _contexto_global():
        return {
            "csrf_token": csrf_token,
            "usuario_actual": usuario_actual(),
        }

    @app.before_request
    def _iniciar_cronometro():
        g.inicio_peticion = time.perf_counter()

    @app.before_request
    def _proteger_csrf():
        if not app.config.get("CSRF_ENABLED", True):
            return None
        if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return None
        if csrf_valido():
            return None
        if request.path.startswith("/api/"):
            return jsonify({
                "success": False,
                "mensaje": "Token de seguridad inválido. Recarga la página.",
            }), 400
        return render_template(
            "error.html",
            codigo=400,
            titulo="Solicitud no válida",
            mensaje=(
                "El formulario expiró o el token de seguridad no es válido. "
                "Vuelve a intentarlo."
            ),
        ), 400

    @app.after_request
    def _cabeceras_seguridad(respuesta):
        # Registro de acceso garantizado: aunque el auto-instrumentado de Flask
        # falle, cada petición deja una traza con su latencia en Application
        # Insights. Nunca se registra el cuerpo ni datos del paciente.
        if telemetria.esta_activa() and not request.path.startswith(
            "/estaticos/"
        ):
            inicio = getattr(g, "inicio_peticion", None)
            duracion = (
                round((time.perf_counter() - inicio) * 1000)
                if inicio is not None
                else -1
            )
            app.logger.info(
                "peticion metodo=%s ruta=%s estado=%s duracion_ms=%s",
                request.method,
                request.path,
                respuesta.status_code,
                duracion,
            )

        respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
        respuesta.headers.setdefault("X-Frame-Options", "DENY")
        respuesta.headers.setdefault("Referrer-Policy", "no-referrer")
        respuesta.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
        if request.path.startswith(
            (
                "/login",
                "/registro",
                "/recuperar",
                "/logout",
                "/paciente",
                "/recepcion",
                "/api/",
            )
        ):
            respuesta.headers.setdefault("Cache-Control", "no-store")
        respuesta.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "script-src 'self'; "
            "img-src 'self' data:; "
            "connect-src 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none'",
        )
        return respuesta

    @app.errorhandler(404)
    def _no_encontrado(error):
        if request.path.startswith("/api/"):
            return jsonify({
                "success": False,
                "mensaje": "No encontramos ese recurso.",
            }), 404
        return render_template(
            "error.html",
            codigo=404,
            titulo="Página no encontrada",
            mensaje="La dirección que buscas no existe o fue movida.",
        ), 404

    @app.errorhandler(413)
    def _demasiado_grande(error):
        if request.path.startswith("/api/"):
            return jsonify({
                "success": False,
                "mensaje": "El mensaje es demasiado largo.",
            }), 413
        return render_template(
            "error.html",
            codigo=413,
            titulo="Contenido demasiado grande",
            mensaje="La información enviada supera el tamaño permitido.",
        ), 413

    @app.errorhandler(500)
    def _error_interno(error):
        if request.path.startswith("/api/"):
            return jsonify({
                "success": False,
                "mensaje": (
                    "Ocurrió un error inesperado. Inténtalo de nuevo."
                ),
            }), 500
        return render_template(
            "error.html",
            codigo=500,
            titulo="Algo salió mal",
            mensaje=(
                "Ocurrió un error inesperado. Vuelve a intentarlo en unos "
                "momentos."
            ),
        ), 500

    from consultorio.web.auth import bp_auth
    from consultorio.web.paciente import bp_paciente
    from consultorio.web.recepcion import bp_recepcion

    app.register_blueprint(bp_auth)
    app.register_blueprint(bp_paciente)
    app.register_blueprint(bp_recepcion)

    # Con la instancia ya creada se genera el span de servidor que Azure
    # Monitor convierte en la tabla `requests`. Sin telemetría no hace nada.
    telemetria.instrumentar_app(app)

    return app
