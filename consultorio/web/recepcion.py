from flask import Blueprint, jsonify, render_template, request

from consultorio.dominio import citas
from consultorio.dominio import recepcion as servicio
from consultorio.web.sesion import requiere_rol, usuario_actual

bp_recepcion = Blueprint("recepcion", __name__)


def _filtros(valores):
    """Normaliza los filtros compartidos por listado y cancelación."""
    return {
        "fecha": (valores.get("fecha") or "").strip() or None,
        "estado": (valores.get("estado") or "").strip() or None,
        "doctor_id": (valores.get("doctor_id") or "").strip() or None,
        "dni": (valores.get("dni") or "").strip() or None,
    }


def _respuesta(resultado, codigo_ok=200):
    codigo = codigo_ok if resultado.get("success") else 400
    return jsonify(resultado), codigo


@bp_recepcion.route("/recepcion")
@requiere_rol("recepcionista")
def panel():
    return render_template("recepcion.html", usuario=usuario_actual())


@bp_recepcion.route("/api/recepcion/pacientes")
@requiere_rol("recepcionista")
def listar_pacientes():
    return jsonify(servicio.listar_pacientes())


@bp_recepcion.route("/api/recepcion/doctores")
@requiere_rol("recepcionista")
def listar_doctores():
    return jsonify(citas.listar_doctores())


@bp_recepcion.route("/api/recepcion/citas")
@requiere_rol("recepcionista")
def listar_citas():
    resultado = servicio.listar_citas(**_filtros(request.args))
    return _respuesta(resultado)


@bp_recepcion.route(
    "/api/recepcion/citas/<int:cita_id>/cancelar", methods=["POST"]
)
@requiere_rol("recepcionista")
def cancelar_cita(cita_id):
    datos = request.get_json(silent=True) or {}
    filtros = _filtros(datos.get("filtros") or {})

    # La cancelación solo acepta una cita visible en el listado filtrado.
    listado = servicio.listar_citas(**filtros)
    if not listado.get("success"):
        return _respuesta(listado)

    ids_filtrados = {str(cita["cita_id"]) for cita in listado["citas"]}
    if str(cita_id) not in ids_filtrados:
        return jsonify({
            "success": False,
            "mensaje": (
                "La cita indicada no está entre los resultados filtrados. "
                "Actualiza la búsqueda e inténtalo de nuevo."
            ),
        }), 409

    resultado = servicio.cancelar_cita_recepcionista(cita_id)
    return _respuesta(resultado)


@bp_recepcion.route("/api/recepcion/doctores", methods=["POST"])
@requiere_rol("recepcionista")
def registrar_doctor():
    datos = request.get_json(silent=True) or {}
    resultado = servicio.registrar_doctor(
        datos.get("nombre"),
        datos.get("especialidad"),
        datos.get("hora_inicio"),
        datos.get("hora_fin"),
        foto=datos.get("foto"),
    )
    return _respuesta(resultado, codigo_ok=201)


@bp_recepcion.route(
    "/api/recepcion/doctores/<int:doctor_id>", methods=["PUT"]
)
@requiere_rol("recepcionista")
def actualizar_doctor(doctor_id):
    datos = request.get_json(silent=True) or {}

    def opcional(campo):
        valor = datos.get(campo)
        if valor is None:
            return None
        valor = str(valor).strip()
        return valor or None

    resultado = servicio.actualizar_doctor(
        doctor_id,
        nombre=opcional("nombre"),
        especialidad=opcional("especialidad"),
        hora_inicio=opcional("hora_inicio"),
        hora_fin=opcional("hora_fin"),
        # Un texto vacío borra la foto; ausente significa «no cambiar».
        foto=(datos.get("foto") or "") if "foto" in datos else None,
    )
    return _respuesta(resultado)
