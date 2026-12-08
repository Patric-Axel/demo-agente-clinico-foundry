const csrf = document.querySelector('meta[name="csrf-token"]').content;

const estado = {
  pacientes: [],
  doctores: [],
  citas: [],
  todasLasCitas: [],
  filtros: { fecha: "", estado: "", doctor_id: "", dni: "" },
  seccion: "pacientes",
  citaAConfirmar: null,
};

const META_SECCIONES = {
  pacientes: {
    titulo: "Pacientes",
    descripcion:
      "Consulta y acompaña a las personas registradas en el consultorio.",
  },
  doctores: {
    titulo: "Doctores",
    descripcion:
      "Gestiona el equipo de especialistas y sus horarios de atención.",
  },
  citas: {
    titulo: "Citas",
    descripcion:
      "Busca, revisa y cancela citas con los mismos filtros del listado.",
  },
};

const $ = (selector, raiz = document) => raiz.querySelector(selector);
const $$ = (selector, raiz = document) => [...raiz.querySelectorAll(selector)];

/* ---------- Utilidades de interfaz ---------- */

function crear(to) {
  return document.createElement(to);
}

function celda(etiqueta, contenido) {
  const td = crear("td");
  td.dataset.etiqueta = etiqueta;
  if (contenido instanceof Node) {
    td.appendChild(contenido);
  } else {
    td.textContent = contenido;
  }
  return td;
}

function persona(principal, secundario) {
  const contenedor = crear("div");
  contenedor.className = "tabla__persona";
  const fuerte = crear("strong");
  fuerte.textContent = principal;
  contenedor.appendChild(fuerte);
  if (secundario) {
    const pequeño = crear("span");
    pequeño.className = "tabla__sub";
    pequeño.textContent = secundario;
    contenedor.appendChild(pequeño);
  }
  return contenedor;
}

function badge(estadoCita) {
  const etiqueta = crear("span");
  etiqueta.className = `estado-badge estado-badge--${estadoCita}`;
  etiqueta.textContent = estadoCita;
  return etiqueta;
}

function filaVacia(columnas, mensaje) {
  const fila = crear("tr");
  fila.className = "tabla__vacio";
  const td = crear("td");
  td.colSpan = columnas;
  td.dataset.etiqueta = "";

  const icono = crear("div");
  icono.className = "tabla__vacio-icono";
  icono.innerHTML =
    '<svg viewBox="0 0 24 24" width="21" height="21" aria-hidden="true"><circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M8 12h8" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>';

  const texto = crear("p");
  texto.textContent = mensaje;

  td.append(icono, texto);
  fila.appendChild(td);
  return fila;
}

function toast(mensaje, tipo = "exito") {
  const contenedor = $("#toasts");
  const aviso = crear("div");
  aviso.className = `toast toast--${tipo}`;
  aviso.setAttribute("role", "status");

  const punto = crear("span");
  punto.className = "toast__punto";
  punto.setAttribute("aria-hidden", "true");

  const texto = crear("span");
  texto.textContent = mensaje;

  aviso.append(punto, texto);
  contenedor.appendChild(aviso);

  window.setTimeout(() => {
    aviso.style.opacity = "0";
    aviso.style.transform = "translateX(12px)";
    aviso.style.transition = "opacity 180ms ease, transform 180ms ease";
    window.setTimeout(() => aviso.remove(), 200);
  }, 4200);
}

async function api(url, opciones = {}) {
  const cabeceras = { "X-CSRF-Token": csrf, ...(opciones.headers || {}) };
  const configuracion = { ...opciones, headers: cabeceras };

  if (configuracion.body && typeof configuracion.body !== "string") {
    configuracion.body = JSON.stringify(configuracion.body);
    cabeceras["Content-Type"] = "application/json";
  }

  const respuesta = await fetch(url, configuracion);

  if (respuesta.status === 401) {
    window.location.href = "/login";
    throw new Error("Tu sesión expiró.");
  }

  if (respuesta.status === 403) {
    window.location.href = "/";
    throw new Error("No tienes permisos para esta acción.");
  }

  let datos = {};
  try {
    datos = await respuesta.json();
  } catch (error) {
    datos = {};
  }

  if (!respuesta.ok || datos.success === false) {
    throw new Error(datos.mensaje || "No se pudo completar la operación.");
  }

  return datos;
}

function parametros(filtros) {
  const query = new URLSearchParams();
  Object.entries(filtros).forEach(([clave, valor]) => {
    if (valor) query.set(clave, valor);
  });
  const texto = query.toString();
  return texto ? `?${texto}` : "";
}

function filtrosActivos() {
  return Object.values(estado.filtros).some(Boolean);
}

/* ---------- Estadísticas ---------- */

function actualizarEstadisticas() {
  $("#stat-pacientes").textContent = estado.pacientes.length;
  $("#stat-doctores").textContent = estado.doctores.length;

  const activas = estado.todasLasCitas.filter(
    (cita) => cita.estado === "reservado" || cita.estado === "confirmado"
  ).length;
  const canceladas = estado.todasLasCitas.filter(
    (cita) => cita.estado === "cancelado"
  ).length;

  $("#stat-activas").textContent = activas;
  $("#stat-canceladas").textContent = canceladas;
}

/* ---------- Pacientes ---------- */

function renderPacientes() {
  const cuerpo = $("#tabla-pacientes");
  cuerpo.replaceChildren();

  const busqueda = ($("#buscar-paciente").value || "").trim().toLowerCase();
  const lista = estado.pacientes.filter((paciente) => {
    if (!busqueda) return true;
    return [paciente.nombre, paciente.dni, paciente.email, paciente.telefono]
      .map((valor) => String(valor || "").toLowerCase())
      .some((valor) => valor.includes(busqueda));
  });

  if (!lista.length) {
    cuerpo.appendChild(
      filaVacia(
        5,
        busqueda
          ? "No encontramos pacientes con esa búsqueda."
          : "Aún no hay pacientes registrados en el consultorio."
      )
    );
  } else {
    lista.forEach((paciente) => {
      const fila = crear("tr");
      fila.append(
        celda("ID", String(paciente.id)),
        celda("Paciente", paciente.nombre),
        celda("DNI", paciente.dni),
        celda("Teléfono", paciente.telefono || "—"),
        celda("Email", paciente.email || "—")
      );
      cuerpo.appendChild(fila);
    });
  }

  $("#resumen-pacientes").textContent = busqueda
    ? `${lista.length} de ${estado.pacientes.length} pacientes`
    : `${estado.pacientes.length} pacientes registrados`;
}

/* ---------- Doctores ---------- */

function renderDoctores() {
  const cuerpo = $("#tabla-doctores");
  cuerpo.replaceChildren();

  if (!estado.doctores.length) {
    cuerpo.appendChild(
      filaVacia(5, "Todavía no hay doctores registrados.")
    );
  } else {
    estado.doctores.forEach((doctor) => {
      const fila = crear("tr");

      const acciones = crear("div");
      acciones.className = "acciones-fila";
      const editar = crear("button");
      editar.type = "button";
      editar.className = "boton-mini";
      editar.textContent = "Editar";
      editar.addEventListener("click", () => abrirDoctor(doctor));
      acciones.appendChild(editar);

      const celdaAcciones = crear("td");
      celdaAcciones.className = "acciones-celda";
      celdaAcciones.dataset.etiqueta = "Acciones";
      celdaAcciones.appendChild(acciones);

      const celdaNombre = celda("Nombre", "");
      if (doctor.foto) {
        const miniatura = crear("img");
        miniatura.className = "tabla__foto";
        miniatura.src = `/estaticos/doctores/${encodeURIComponent(doctor.foto)}`;
        miniatura.alt = "";
        miniatura.loading = "lazy";
        miniatura.width = 34;
        miniatura.height = 34;
        celdaNombre.appendChild(miniatura);
      }
      celdaNombre.appendChild(document.createTextNode(doctor.nombre));

      fila.append(
        celda("ID", String(doctor.id)),
        celdaNombre,
        celda("Especialidad", doctor.especialidad),
        celda("Horario", `${doctor.hora_inicio} – ${doctor.hora_fin}`),
        celdaAcciones
      );
      cuerpo.appendChild(fila);
    });
  }

  $("#resumen-doctores").textContent =
    `${estado.doctores.length} especialistas en el equipo`;
}

/* ---------- Citas ---------- */

function renderCitas() {
  const cuerpo = $("#tabla-citas");
  cuerpo.replaceChildren();

  if (!estado.citas.length) {
    cuerpo.appendChild(
      filaVacia(
        7,
        filtrosActivos()
          ? "No hay citas que coincidan con los filtros."
          : "Todavía no hay citas registradas."
      )
    );
  } else {
    estado.citas.forEach((cita) => {
      const fila = crear("tr");

      const celdaAcciones = crear("td");
      celdaAcciones.className = "acciones-celda";
      celdaAcciones.dataset.etiqueta = "Acciones";

      if (cita.estado === "confirmado") {
        const acciones = crear("div");
        acciones.className = "acciones-fila";
        const cancelar = crear("button");
        cancelar.type = "button";
        cancelar.className = "boton-mini boton-mini--peligro";
        cancelar.textContent = "Cancelar";
        cancelar.addEventListener("click", () => abrirCancelacion(cita));
        acciones.appendChild(cancelar);
        celdaAcciones.appendChild(acciones);
      } else {
        celdaAcciones.textContent = "—";
      }

      fila.append(
        celda("ID", String(cita.cita_id)),
        celda("Paciente", persona(cita.paciente, `DNI ${cita.dni}`)),
        celda("Doctor", persona(cita.doctor, cita.especialidad)),
        celda("Fecha", cita.fecha),
        celda("Hora", cita.hora),
        celda("Estado", badge(cita.estado)),
        celdaAcciones
      );
      cuerpo.appendChild(fila);
    });
  }

  const total = estado.citas.length;
  $("#resumen-citas").textContent = filtrosActivos()
    ? `${total} coincidencia${total === 1 ? "" : "s"} con los filtros aplicados`
    : `${total} cita${total === 1 ? "" : "s"} registrada${total === 1 ? "" : "s"}`;
}

/* ---------- Carga de datos ---------- */

function llenarSelectDoctor() {
  const select = $("#filtro-doctor");
  const actual = select.value;
  select.replaceChildren();

  const todos = crear("option");
  todos.value = "";
  todos.textContent = "Todos";
  select.appendChild(todos);

  estado.doctores.forEach((doctor) => {
    const opcion = crear("option");
    opcion.value = String(doctor.id);
    opcion.textContent = doctor.nombre;
    select.appendChild(opcion);
  });

  select.value = estado.filtros.doctor_id || actual || "";
}

async function cargarCitas(filtros) {
  const datos = await api(
    `/api/recepcion/citas${parametros(filtros)}`
  );
  estado.citas = datos.citas;
  renderCitas();
}

async function recargarCitas() {
  const [todas, filtradas] = await Promise.all([
    api("/api/recepcion/citas"),
    api(`/api/recepcion/citas${parametros(estado.filtros)}`),
  ]);
  estado.todasLasCitas = todas.citas;
  estado.citas = filtradas.citas;
  renderCitas();
  actualizarEstadisticas();
}

async function recargarTodo(mostrarAviso = false) {
  const [pacientes, doctores] = await Promise.all([
    api("/api/recepcion/pacientes"),
    api("/api/recepcion/doctores"),
  ]);

  estado.pacientes = pacientes.pacientes;
  estado.doctores = doctores.doctores;

  llenarSelectDoctor();
  renderPacientes();
  renderDoctores();
  await recargarCitas();

  if (mostrarAviso) {
    toast("Datos actualizados.");
  }
}

/* ---------- Navegación ---------- */

function mostrarSeccion(nombre) {
  estado.seccion = nombre;
  const meta = META_SECCIONES[nombre];

  $$("[data-seccion]").forEach((boton) => {
    boton.classList.toggle("activo", boton.dataset.seccion === nombre);
  });

  Object.keys(META_SECCIONES).forEach((clave) => {
    const seccion = $(`#seccion-${clave}`);
    if (seccion) seccion.hidden = clave !== nombre;
  });

  $("#titulo-seccion").textContent = meta.titulo;
  $("#descripcion-seccion").textContent = meta.descripcion;
}

/* ---------- Modal de doctor ---------- */

const dialogoDoctor = $("#dialogo-doctor");
const formDoctor = $("#form-doctor");
const errorDoctor = $("#error-doctor");
const guardarDoctor = $("#guardar-doctor");
const entradaFoto = $("#doctor-foto");
const vistaFoto = $("#doctor-foto-preview");

function actualizarVistaFoto() {
  const archivo = entradaFoto.value.trim();
  if (!archivo) {
    vistaFoto.hidden = true;
    vistaFoto.removeAttribute("src");
    return;
  }
  vistaFoto.src = `/estaticos/doctores/${encodeURIComponent(archivo)}`;
  vistaFoto.hidden = false;
}

entradaFoto.addEventListener("input", actualizarVistaFoto);
vistaFoto.addEventListener("error", () => {
  vistaFoto.hidden = true;
});

function abrirDoctor(doctor = null) {
  formDoctor.reset();
  errorDoctor.hidden = true;
  errorDoctor.textContent = "";

  if (doctor) {
    $("#titulo-dialogo-doctor").textContent = "Actualizar doctor";
    guardarDoctor.textContent = "Guardar cambios";
    $("#doctor-id").value = String(doctor.id);
    $("#doctor-nombre").value = doctor.nombre;
    $("#doctor-especialidad").value = doctor.especialidad;
    $("#doctor-inicio").value = doctor.hora_inicio;
    $("#doctor-fin").value = doctor.hora_fin;
    entradaFoto.value = doctor.foto || "";
  } else {
    $("#titulo-dialogo-doctor").textContent = "Registrar doctor";
    guardarDoctor.textContent = "Guardar doctor";
    $("#doctor-id").value = "";
    $("#doctor-inicio").value = "09:00";
    $("#doctor-fin").value = "17:00";
    entradaFoto.value = "";
  }

  actualizarVistaFoto();
  dialogoDoctor.showModal();
  window.setTimeout(() => $("#doctor-nombre").focus(), 60);
}

formDoctor.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  errorDoctor.hidden = true;

  const id = $("#doctor-id").value;
  const datos = {
    nombre: $("#doctor-nombre").value.trim(),
    especialidad: $("#doctor-especialidad").value.trim(),
    hora_inicio: $("#doctor-inicio").value,
    hora_fin: $("#doctor-fin").value,
    foto: entradaFoto.value.trim(),
  };

  guardarDoctor.disabled = true;
  const textoOriginal = guardarDoctor.textContent;
  guardarDoctor.textContent = "Guardando…";

  try {
    if (id) {
      await api(`/api/recepcion/doctores/${id}`, {
        method: "PUT",
        body: datos,
      });
      toast("Doctor actualizado correctamente.");
    } else {
      await api("/api/recepcion/doctores", {
        method: "POST",
        body: datos,
      });
      toast("Doctor registrado correctamente.");
    }

    dialogoDoctor.close();
    await recargarTodo();
  } catch (error) {
    errorDoctor.textContent = error.message;
    errorDoctor.hidden = false;
  } finally {
    guardarDoctor.disabled = false;
    guardarDoctor.textContent = textoOriginal;
  }
});

/* ---------- Modal de cancelación ---------- */

const dialogoCancelar = $("#dialogo-cancelar");
const errorCancelar = $("#error-cancelar");
const confirmarCancelar = $("#confirmar-cancelar");

function abrirCancelacion(cita) {
  estado.citaAConfirmar = cita;
  errorCancelar.hidden = true;
  errorCancelar.textContent = "";

  $("#cancelar-paciente").textContent = `${cita.paciente} · ${cita.dni}`;
  $("#cancelar-doctor").textContent = `${cita.doctor} · ${cita.especialidad}`;
  $("#cancelar-fecha").textContent = `${cita.fecha} a las ${cita.hora}`;
  $("#cancelar-id").textContent = `#${cita.cita_id}`;

  dialogoCancelar.showModal();
}

confirmarCancelar.addEventListener("click", async () => {
  const cita = estado.citaAConfirmar;
  if (!cita) return;

  confirmarCancelar.disabled = true;
  const textoOriginal = confirmarCancelar.textContent;
  confirmarCancelar.textContent = "Cancelando…";
  errorCancelar.hidden = true;

  try {
    const resultado = await api(
      `/api/recepcion/citas/${cita.cita_id}/cancelar`,
      {
        method: "POST",
        body: { filtros: estado.filtros },
      }
    );

    dialogoCancelar.close();
    toast(resultado.mensaje || "Cita cancelada correctamente.");
    await recargarCitas();
  } catch (error) {
    errorCancelar.textContent = error.message;
    errorCancelar.hidden = false;
  } finally {
    confirmarCancelar.disabled = false;
    confirmarCancelar.textContent = textoOriginal;
  }
});

/* ---------- Eventos generales ---------- */

$$("[data-seccion]").forEach((boton) => {
  boton.addEventListener("click", () => mostrarSeccion(boton.dataset.seccion));
});

$$("[data-cerrar]").forEach((boton) => {
  boton.addEventListener("click", () => {
    const dialogo = document.getElementById(boton.dataset.cerrar);
    if (dialogo) dialogo.close();
  });
});

$$(".modal").forEach((dialogo) => {
  dialogo.addEventListener("click", (evento) => {
    if (evento.target === dialogo) dialogo.close();
  });
});

$("#nuevo-doctor").addEventListener("click", () => abrirDoctor());

$("#buscar-paciente").addEventListener("input", renderPacientes);

$("#filtros-citas").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  estado.filtros = {
    fecha: $("#filtro-fecha").value,
    estado: $("#filtro-estado").value,
    doctor_id: $("#filtro-doctor").value,
    dni: $("#filtro-dni").value.trim(),
  };

  const boton = evento.submitter;
  if (boton) boton.disabled = true;

  try {
    await cargarCitas(estado.filtros);
  } catch (error) {
    toast(error.message, "error");
  } finally {
    if (boton) boton.disabled = false;
  }
});

$("#limpiar-filtros").addEventListener("click", async () => {
  $("#filtros-citas").reset();
  estado.filtros = { fecha: "", estado: "", doctor_id: "", dni: "" };
  try {
    await cargarCitas(estado.filtros);
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#refrescar").addEventListener("click", async (evento) => {
  const boton = evento.currentTarget;
  boton.disabled = true;
  try {
    await recargarTodo(true);
  } catch (error) {
    toast(error.message, "error");
  } finally {
    boton.disabled = false;
  }
});

/* ---------- Arranque ---------- */

(async function iniciar() {
  mostrarSeccion("pacientes");
  try {
    await recargarTodo();
  } catch (error) {
    toast(error.message, "error");
  }
})();
