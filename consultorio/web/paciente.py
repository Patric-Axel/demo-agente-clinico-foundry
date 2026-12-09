import time

from flask import (
    Blueprint,
    current_app,
    jsonify,
    render_template,
    request,
    session,
)

from consultorio.agente.cliente import Conversacion
from consultorio.dominio import citas
from consultorio.web.sesion import requiere_rol, usuario_actual

bp_paciente = Blueprint("paciente", __name__)

LONGITUD_MAXIMA_MENSAJE = 2000


def _milisegundos(inicio):
    return round((time.perf_counter() - inicio) * 1000)


@bp_paciente.route("/paciente")
@requiere_rol("paciente")
def chat():
    return render_template("chat.html", usuario=usuario_actual())


@bp_paciente.route("/api/doctores")
@requiere_rol("paciente")
def api_doctores():
    return jsonify(citas.catalogo_doctores(
        consulta=request.args.get("q"),
        especialidad=request.args.get("especialidad"),
        pagina=request.args.get("pagina", 1),
    ))


@bp_paciente.route("/api/chat", methods=["POST"])
@requiere_rol("paciente")
def api_chat():
    datos = request.get_json(silent=True) or {}
    mensaje = str(datos.get("mensaje") or "").strip()

    if not mensaje:
        return jsonify({
            "success": False,
            "mensaje": "Escribe un mensaje antes de enviar.",
        }), 400

    if len(mensaje) > LONGITUD_MAXIMA_MENSAJE:
        return jsonify({
            "success": False,
            "mensaje": (
                "Tu mensaje es demasiado largo. Intenta resumirlo un poco."
            ),
        }), 400

    usuario = usuario_actual()
    conversacion = Conversacion(session.get("conv_respuesta_id"))
    inicio = time.perf_counter()

    try:
        respuesta = conversacion.preguntar(mensaje, usuario["id"])
    except Exception:
        # El detalle queda en el registro del servidor, nunca en la respuesta.
        current_app.logger.exception(
            "chat_fallido duracion_ms=%s",
            _milisegundos(inicio),
        )
        return jsonify({
            "success": False,
            "mensaje": (
                "No pude conectar con el asistente en este momento. "
                "Inténtalo de nuevo en unos minutos."
            ),
        }), 502

    # Solo métricas: nunca se registra el texto del paciente.
    current_app.logger.info(
        "chat_atendido duracion_ms=%s longitud=%s",
        _milisegundos(inicio),
        len(mensaje),
    )

    session["conv_respuesta_id"] = conversacion.ultima_respuesta_id

    return jsonify({"success": True, "respuesta": respuesta})


@bp_paciente.route("/api/reiniciar", methods=["POST"])
@requiere_rol("paciente")
def api_reiniciar():
    session.pop("conv_respuesta_id", None)
    return jsonify({
        "success": True,
        "mensaje": "Conversación reiniciada.",
    })
