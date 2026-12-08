/* Catálogo de especialistas de la vista del paciente. */

const listaCatalogo = document.getElementById("catalogo-lista");
const resumenCatalogo = document.getElementById("catalogo-resumen");
const filtroNombre = document.getElementById("filtro-nombre");
const filtroEspecialidad = document.getElementById("filtro-especialidad");
const paginacion = document.getElementById("catalogo-paginacion");
const botonAnterior = document.getElementById("pagina-anterior");
const botonSiguiente = document.getElementById("pagina-siguiente");
const estadoPagina = document.getElementById("pagina-estado");

const baseFotos = listaCatalogo.dataset.base || "";
const ESPERA_BUSQUEDA_MS = 250;

const catalogo = {
  pagina: 1,
  consulta: "",
  especialidad: "",
  paginas: 1,
  cargando: false,
  especialidadesCargadas: false,
};

let temporizador = null;
let peticionActual = null;

function iniciales(nombre) {
  const palabras = String(nombre || "").trim().split(/\s+/).slice(0, 2);
  const letras = palabras.map((palabra) => palabra.charAt(0)).join("");
  return letras.toUpperCase() || "?";
}

function crearTarjeta(doctor) {
  const item = document.createElement("li");
  item.className = "doctor-card";

  let foto;
  if (doctor.foto) {
    foto = document.createElement("img");
    foto.className = "doctor-card__foto";
    foto.src = `${baseFotos}${encodeURIComponent(doctor.foto)}`;
    foto.alt = `Foto de ${doctor.nombre}`;
    foto.loading = "lazy";
    foto.decoding = "async";
    foto.width = 96;
    foto.height = 96;
    foto.addEventListener("error", () => {
      foto.replaceWith(crearIniciales(doctor.nombre));
    });
  } else {
    foto = crearIniciales(doctor.nombre);
  }

  const datos = document.createElement("div");
  datos.className = "doctor-card__datos";

  const nombre = document.createElement("strong");
  nombre.className = "doctor-card__nombre";
  nombre.textContent = doctor.nombre;

  const especialidad = document.createElement("span");
  especialidad.className = "doctor-card__especialidad";
  especialidad.textContent = doctor.especialidad;

  const horario = document.createElement("span");
  horario.className = "doctor-card__horario";
  horario.textContent = `${doctor.hora_inicio} – ${doctor.hora_fin}`;

  datos.append(nombre, especialidad, horario);
  item.append(foto, datos);
  return item;
}

function crearIniciales(nombre) {
  const marcador = document.createElement("div");
  marcador.className = "doctor-card__foto doctor-card__foto--iniciales";
  marcador.setAttribute("aria-hidden", "true");
  marcador.textContent = iniciales(nombre);
  return marcador;
}

function mensajeVacio(texto) {
  const item = document.createElement("li");
  item.className = "catalogo__vacio";
  item.textContent = texto;
  return item;
}

function actualizarResumen(total) {
  const filtrando = Boolean(catalogo.consulta || catalogo.especialidad);
  if (!total) {
    resumenCatalogo.textContent = filtrando
      ? "Ningún especialista coincide con la búsqueda."
      : "Todavía no hay especialistas registrados.";
    return;
  }
  const sufijo = filtrando ? " que coinciden con tu búsqueda" : " en el equipo";
  resumenCatalogo.textContent = `${total} especialista${total === 1 ? "" : "s"}${sufijo}`;
}

function actualizarPaginacion() {
  const hayVarias = catalogo.paginas > 1;
  paginacion.hidden = !hayVarias;
  if (!hayVarias) {
    return;
  }
  estadoPagina.textContent = `Página ${catalogo.pagina} de ${catalogo.paginas}`;
  botonAnterior.disabled = catalogo.pagina <= 1;
  botonSiguiente.disabled = catalogo.pagina >= catalogo.paginas;
}

function rellenarEspecialidades(especialidades) {
  if (catalogo.especialidadesCargadas || !Array.isArray(especialidades)) {
    return;
  }
  especialidades.forEach((nombre) => {
    const opcion = document.createElement("option");
    opcion.value = nombre;
    opcion.textContent = nombre;
    filtroEspecialidad.appendChild(opcion);
  });
  catalogo.especialidadesCargadas = true;
}

function renderCatalogo(datos) {
  listaCatalogo.replaceChildren();
  const doctores = Array.isArray(datos.doctores) ? datos.doctores : [];

  if (!doctores.length) {
    listaCatalogo.appendChild(
      mensajeVacio("Prueba con otro nombre o cambia la especialidad.")
    );
  } else {
    doctores.forEach((doctor) => {
      listaCatalogo.appendChild(crearTarjeta(doctor));
    });
  }

  catalogo.pagina = datos.pagina || 1;
  catalogo.paginas = datos.paginas || 1;
  actualizarResumen(datos.total || 0);
  actualizarPaginacion();
}

async function cargarCatalogo() {
  if (peticionActual) {
    peticionActual.abort();
  }
  peticionActual = new AbortController();
  catalogo.cargando = true;
  listaCatalogo.setAttribute("aria-busy", "true");

  const parametros = new URLSearchParams({ pagina: String(catalogo.pagina) });
  if (catalogo.consulta) {
    parametros.set("q", catalogo.consulta);
  }
  if (catalogo.especialidad) {
    parametros.set("especialidad", catalogo.especialidad);
  }

  try {
    const respuesta = await fetch(`/api/doctores?${parametros.toString()}`, {
      headers: { Accept: "application/json" },
      signal: peticionActual.signal,
    });
    if (!respuesta.ok) {
      throw new Error("No se pudo cargar el catálogo.");
    }
    const datos = await respuesta.json();
    rellenarEspecialidades(datos.especialidades);
    renderCatalogo(datos);
  } catch (error) {
    if (error.name === "AbortError") {
      return;
    }
    listaCatalogo.replaceChildren(
      mensajeVacio("No pudimos cargar el catálogo. Inténtalo de nuevo.")
    );
    resumenCatalogo.textContent = "Catálogo no disponible.";
    paginacion.hidden = true;
  } finally {
    catalogo.cargando = false;
    listaCatalogo.removeAttribute("aria-busy");
  }
}

function buscarConEspera() {
  window.clearTimeout(temporizador);
  temporizador = window.setTimeout(() => {
    catalogo.pagina = 1;
    cargarCatalogo();
  }, ESPERA_BUSQUEDA_MS);
}

filtroNombre.addEventListener("input", () => {
  catalogo.consulta = filtroNombre.value.trim();
  buscarConEspera();
});

filtroEspecialidad.addEventListener("change", () => {
  catalogo.especialidad = filtroEspecialidad.value;
  catalogo.pagina = 1;
  cargarCatalogo();
});

botonAnterior.addEventListener("click", () => {
  if (catalogo.pagina > 1) {
    catalogo.pagina -= 1;
    cargarCatalogo();
  }
});

botonSiguiente.addEventListener("click", () => {
  if (catalogo.pagina < catalogo.paginas) {
    catalogo.pagina += 1;
    cargarCatalogo();
  }
});

document.querySelectorAll(".sugerencia").forEach((boton) => {
  const texto = boton.dataset.sugerencia || "";
  if (!/doctor|especialista/i.test(texto)) {
    return;
  }
  boton.addEventListener("click", () => {
    const panel = document.getElementById("titulo-catalogo");
    if (panel && panel.scrollIntoView) {
      panel.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  });
});

cargarCatalogo();
