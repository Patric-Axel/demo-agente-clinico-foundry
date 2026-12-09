# Uso

La web detecta el rol al iniciar sesión: los pacientes entran al chat con
Alicia y la recepción al panel administrativo. La consola (`app.py`) ofrece los
mismos flujos para demos y depuración.

## Pacientes

1. Entra a la web y elige **Crear una cuenta** (DNI, nombre, teléfono, email y
   contraseña de mínimo 8 caracteres).
2. Inicia sesión con **DNI + contraseña**.
3. Conversa con Alicia: pide especialistas, consulta horarios, reserva,
   confirma, cancela o revisa tus citas.
4. A la derecha del chat está el **catálogo de especialistas**: tarjetas con
   foto, nombre, especialidad y horario, con búsqueda por nombre, filtro por
   especialidad y paginación de 6 en 6.
5. El botón de reinicio limpia la conversación (no la sesión); el botón de
   salida cierra sesión.

Cada paciente solo puede ver y modificar sus propios datos. Las herramientas del
modelo reciben el paciente desde la sesión, nunca desde el texto del chat.

## Catálogo de especialistas

El catálogo es de solo lectura y usa `GET /api/doctores`:

| Parámetro      | Descripción                                      |
|----------------|--------------------------------------------------|
| `q`            | Búsqueda parcial por nombre; ignora acentos      |
| `especialidad` | Filtro exacto por especialidad                   |
| `pagina`       | Página solicitada (1 por defecto)                |

La respuesta incluye `total`, `pagina`, `paginas`, `por_pagina`,
`especialidades` y `doctores`. El servidor devuelve 6 por página y ajusta una
página fuera de rango a la última. La búsqueda se hace en Python para que
«maria» encuentre a «María». En pantallas menores a 1080 px el catálogo pasa
debajo del chat.

## Recuperación de contraseña

Si olvidaste tu contraseña, usa **¿Olvidaste tu contraseña?** en el login:
indica tu DNI y el correo registrado y abre el enlace recibido para crear una
nueva. El enlace vence en 30 minutos y solo puede usarse una vez. En la consola,
la opción **3) Recuperar contraseña** ofrece el mismo flujo.

Con ACS o SMTP configurados el enlace nunca se muestra en pantalla; sin envío
real (modo demo) se imprime en consola y se muestra en la web.

## Recepcionista

La cuenta se crea automáticamente la primera vez que se inicializa la base:

| Campo      | Valor               |
|------------|---------------------|
| DNI        | `70000001`          |
| Contraseña | `recepcion123`      |
| Nombre     | `Recepción Central` |

Al iniciar sesión, la web detecta el rol y abre el panel administrativo (no usa
el chat):

1. **Pacientes**: listado con búsqueda por nombre, DNI o email.
2. **Doctores**: listado del equipo con miniatura, alta y edición de horarios.
   El campo **Foto** es opcional: se indica solo el nombre del archivo dentro de
   `consultorio/web/estaticos/doctores/` (por ejemplo `elena-ruiz.jpg`). Si se
   deja vacío, la tarjeta muestra las iniciales.
3. **Citas**: filtros por fecha, estado, doctor y DNI.
4. **Cancelar**: se buscan las citas con los mismos filtros del listado y solo
   se puede cancelar una cita confirmada que aparezca en esos resultados.
5. **Cerrar sesión**.

La recepcionista no puede registrarse desde el formulario de pacientes; su
cuenta es precargada. El registro rechaza el DNI y el email de recepción.

## Diseño web

- Paleta cálida (crema, terracota y salvia), tipografía Fraunces + Inter y
  tarjetas con sombras suaves.
- Acceso con panel de marca y formulario; chat con burbujas, sugerencias,
  indicador de escritura y composer autoajustable.
- Catálogo del paciente en dos columnas: chat a la izquierda y tarjetas de
  especialistas a la derecha, con foto cuadrada, filtros y paginación; en móvil
  se apila debajo del chat.
- Panel de recepción con navegación lateral, estadísticas, filtros, tablas
  responsive y modales nativos para doctores y cancelaciones.
- Respeta `prefers-reduced-motion`, incluye foco visible, etiquetas accesibles y
  renderiza los mensajes con `textContent` para evitar XSS.

## Documentos relacionados

- [Arquitectura](arquitectura.md)
- [Despliegue en Azure](despliegue.md)
- [Desarrollo, reglas y pruebas](desarrollo.md)
