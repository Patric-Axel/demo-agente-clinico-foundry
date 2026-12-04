document.querySelectorAll(".ver-password").forEach((boton) => {
  boton.addEventListener("click", () => {
    const input = document.getElementById(boton.dataset.objetivo);
    if (!input) return;

    const mostrar = input.type === "password";
    input.type = mostrar ? "text" : "password";
    boton.classList.toggle("activo", mostrar);
    boton.setAttribute(
      "aria-label",
      mostrar ? "Ocultar contraseña" : "Mostrar contraseña"
    );
    boton.setAttribute(
      "title",
      mostrar ? "Ocultar contraseña" : "Mostrar contraseña"
    );
    input.focus({ preventScroll: true });
  });
});
