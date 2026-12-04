const csrf = document.querySelector('meta[name="csrf-token"]').content;

const hilo = document.getElementById("hilo");
const bienvenida = document.getElementById("bienvenida");
const mensajes = document.getElementById("mensajes");
const escribiendo = document.getElementById("escribiendo");
const formulario = document.getElementById("form-chat");
const entrada = document.getElementById("mensaje");
const botonEnviar = document.getElementById("enviar");
const botonReiniciar = document.getElementById("reiniciar");

let ocupado = false;

function irAlFinal() {
  hilo.scrollTop = hilo.scrollHeight;
}

function ajustarAltura() {
  entrada.style.height = "auto";
  entrada.style.height = `${Math.min(entrada.scrollHeight, 132)}px`;
}

function ocultarBienvenida() {
  if (bienvenida) {
    bienvenida.hidden = true;
  }
}

function agregarMensaje(texto, autor) {
  ocultarBienvenida();

  const articulo = document.createElement("article");
  articulo.className = `mensaje mensaje--${autor}`;

  if (autor === "asistente") {
    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.setAttribute("aria-hidden", "true");
    avatar.textContent = "A";
    articulo.appendChild(avatar);
  }

  const burbuja = document.createElement("div");
  burbuja.className = "burbuja";
  burbuja.textContent = texto;
  articulo.appendChild(burbuja);

  mensajes.appendChild(articulo);
  irAlFinal();
}

function mostrarEscribiendo(visible) {
  escribiendo.hidden = !visible;
  if (visible) {
    ocultarBienvenida();
    irAlFinal();
  }
}

function bloquear(bloqueado) {
  ocupado = bloqueado;
  botonEnviar.disabled = bloqueado;
  entrada.disabled = bloqueado;
}

async function enviarMensaje(textoBruto) {
  const texto = String(textoBruto || "").trim();
  if (!texto || ocupado) return;

  agregarMensaje(texto, "usuario");
  entrada.value = "";
  ajustarAltura();
  bloquear(true);
  mostrarEscribiendo(true);

  try {
    const respuesta = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": csrf,
      },
      body: JSON.stringify({ mensaje: texto }),
    });

    if (respuesta.status === 401) {
      window.location.href = "/login";
      return;
    }

    let datos = {};
    try {
      datos = await respuesta.json();
    } catch (error) {
      datos = {};
    }

    if (!respuesta.ok || datos.success === false) {
      throw new Error(
        datos.mensaje || "No pude procesar tu mensaje. Inténtalo otra vez."
      );
    }

    agregarMensaje(datos.respuesta, "asistente");
  } catch (error) {
    agregarMensaje(
      `No pude responder en este momento. ${error.message}`,
      "error"
    );
  } finally {
    mostrarEscribiendo(false);
    bloquear(false);
    entrada.focus();
    irAlFinal();
  }
}

formulario.addEventListener("submit", (evento) => {
  evento.preventDefault();
  enviarMensaje(entrada.value);
});

entrada.addEventListener("input", ajustarAltura);

entrada.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter" && !evento.shiftKey && !evento.isComposing) {
    evento.preventDefault();
    formulario.requestSubmit();
  }
});

document.querySelectorAll("[data-sugerencia]").forEach((boton) => {
  boton.addEventListener("click", () => {
    enviarMensaje(boton.dataset.sugerencia);
  });
});

botonReiniciar.addEventListener("click", async () => {
  if (ocupado) return;

  botonReiniciar.disabled = true;

  try {
    const respuesta = await fetch("/api/reiniciar", {
      method: "POST",
      headers: { "X-CSRF-Token": csrf },
    });

    if (respuesta.status === 401) {
      window.location.href = "/login";
      return;
    }

    if (!respuesta.ok) {
      throw new Error("No se pudo reiniciar la conversación.");
    }

    mensajes.replaceChildren();
    ocultarBienvenida();
    if (bienvenida) {
      bienvenida.hidden = false;
    }
    irAlFinal();
    entrada.focus();
  } catch (error) {
    agregarMensaje(error.message, "error");
  } finally {
    botonReiniciar.disabled = false;
  }
});

ajustarAltura();
entrada.focus();
