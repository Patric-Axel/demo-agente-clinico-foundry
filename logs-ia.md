# Log de interacciones con IA

Registro autoincremental de tareas asistidas por IA.
Cada nueva tarea añade una sección numerada al final del archivo.

---

## Tarea 1

- **Fecha:** 2026-12-02
- **Detalle de la tarea:** Crear `AGENTS.md` con instrucciones compactas para futuras sesiones de OpenCode.
- **Prompt inicial:** «Create or update `AGENTS.md` for this repository…»
- **Propuesta de la IA:** Documentar comandos reales (`python app.py`, `database.py`, `ver_registros.py`), el formato de tools de la Responses API, variables de entorno no autoloaded y los bugs conocidos (dni faltante, doble llamada en el bucle).
- **Mi decisión:** Aprobado tal cual; se documentaron los bugs sin corregirlos.

---

## Tarea 2

- **Fecha:** 2026-12-02
- **Detalle de la tarea:** Extender el proyecto con login y registro de pacientes, acceso solo a los datos propios, reserva de citas con un único horario activo por fecha y hora en todo el consultorio, cancelación solo de citas confirmadas, horario de 08:00 a 18:00, sesiones de 45 minutos y citas que inician en horas exactas.
- **Prompt inicial:** «vamos a extender el proyecto pues ahora tendrá un login y registro, cada usuario solo podrá acceder a sus datos y consultar por sus datos. Para la función registrar, podrá registrarse una sola cita en el mismo horario… podrá cancelar solo una cita confirmada. El horario será de 8am a 6pm… cada sesión de cita dura 45 minutos y los registros e inicio de cita son en horas exactas…»
- **Propuesta de la IA:** Login por DNI con PBKDF2, sesión en memoria y tools cerradas sobre el `paciente_id`; estados `reservado`/`confirmado`/`cancelado`/`expirado`; reserva temporal de 5 minutos con índice único parcial `(fecha, hora)`; validación de horas exactas, horario del doctor y fecha no pasada; suite de 24 pruebas con SQLite temporal; migración automática de la base existente y actualización de documentación.
- **Mi decisión:** Aprobado. Se implementó con unicidad global, login por DNI, reserva de 5 minutos antes de confirmar y corrección del doble llamado al modelo en el bucle del chat.

---

## Tarea 3

- **Fecha:** 2026-12-03
- **Detalle de la tarea:** Añadir un rol de recepcionista precargado con login, listados de pacientes/doctores/citas, cancelación de citas, registro y actualización de doctores; después empaquetar el proyecto por responsabilidades e implementar el menú administrativo.
- **Prompt inicial:** «agregar un rol de recepcionista… que pueda ver pacientes, ver doctores, ver citas, cancelar citas, registrar doctores y actualizar doctores… realizar el menu administrativo y empaquetar el proyecto por responsabilidades.»
- **Propuesta de la IA:** Login unificado por DNI que devuelve `rol`; tabla `recepcionistas` con seed idempotente (`70000001` / `recepcion123`); PBKDF2 extraído a `seguridad/passwords.py`; servicios administrativos en `dominio/recepcion.py`; menú de consola sin chat en `interfaz/admin.py`; reestructuración en paquetes `datos`, `seguridad`, `autenticacion`, `dominio`, `agente`, `interfaz` y `herramientas`; pruebas TDD para cada función hasta 87 casos.
- **Mi decisión:** Aprobado por funciones (login, listar pacientes, listar citas, cancelar, registrar doctor, actualizar doctor) y luego el menú administrativo con el empaquetado; se mantuvo el chat exclusivo para pacientes y la cancelación administrativa por `cita_id` sin filtrar por paciente.

---

## Tarea 4

- **Fecha:** 2026-12-03
- **Detalle de la tarea:** Instruir al agente para que registre cada instrucción en `logs-ia.md` y añadir la regla de que el paciente no puede cancelar una cita confirmada con menos de 24 horas de anticipación, derivándolo a recepción en ese caso.
- **Prompt inicial:** «agreagar al agente que cada instruccion se registra en el logs-ia.md. Realicemos algunos ajustes. el paciente no puede cancelar una cita confirmada con menos de 24 horas de anticipacion en ese caso el agente debe derivarlo o recomendarle que se contacte con un recepcionista o asesor.»
- **Propuesta de la IA:** Documentar la obligación de registrar cada pedido en `logs-ia.md`; añadir `CANCELACION_MINIMA_HORAS = 24` y validar la anticipación en `cancelar_cita`; mantener la cancelación de recepción sin esa restricción; actualizar el system prompt y la descripción de la tool para derivar a recepción; pruebas TDD para 23 h, 25 h, cancelación por recepción y contenido del prompt.
- **Mi decisión:** Aprobado. Se aplicó la regla solo al paciente y se mantuvo la cancelación administrativa sin límite de anticipación.

---

## Tarea 5

- **Fecha:** 2026-12-03
- **Detalle de la tarea:** En el perfil de recepcionista, la cancelación de citas debe usar los mismos filtros que el listado de citas.
- **Prompt inicial:** «otra observacion para cancelar la cita en perfil de recepcionista debe tener los mismos filtros que el listado»
- **Propuesta de la IA:** Extraer `_pedir_filtros_citas` y `_imprimir_citas` en `interfaz/admin.py`, compartidos por listado y cancelación; al cancelar, pedir fecha, estado, doctor y DNI, mostrar las coincidencias y aceptar solo un `cita_id` de los resultados filtrados antes de confirmar. Pruebas TDD para filtros aplicados, ID fuera de resultados y ausencia de coincidencias.
- **Mi decisión:** Aprobado. La cancelación ahora replica el flujo de búsqueda del listado y evita cancelar una cita que no esté entre los resultados mostrados.

---

## Tarea 6

- **Fecha:** 2026-12-03
- **Detalle de la tarea:** Migrar el proyecto de consola a una interfaz web manteniendo la consola, con paridad funcional para pacientes y recepción, y un diseño responsive, moderno, cálido y cuidado en UX/UI.
- **Prompt inicial:** «queremos realizar la migracion de este proyecto a un proyecto web y dejar la consola» · «una web responsiba, moderna y calida, con diseño UX/UI»
- **Propuesta de la IA:** Añadir Flask + Jinja + JS vanilla sin build step sobre el dominio existente: `crear_app()` con sesión firmada, CSRF, decoradores de rol y cabeceras de seguridad; chat del paciente con `Conversacion` por sesión (`previous_response_id` en la cookie); panel de recepción con listados, filtros, cancelación validada contra el listado filtrado y CRUD de doctores; SQLite con `busy_timeout` y WAL con fallback; diseño cálido en crema, terracota y salvia con tipografía Fraunces + Inter, tarjetas suaves, modales nativos, tablas responsive, estados vacíos, toasts, accesibilidad y `prefers-reduced-motion`. Mantener `app.py` y las pruebas de consola intactas, y añadir 35 pruebas web con SQLite temporal y el agente mockeado.
- **Mi decisión:** Aprobado. Se implementó la web completa en `web.py` y `consultorio/web/`, se conservó la consola con el envoltorio de compatibilidad del agente, se añadieron `requirements.txt`, configuración de `SECRET_KEY`/`SQLITE_JOURNAL`, documentación y pruebas. Resultado: 129 pruebas en verde (94 previas + 35 web). Ajustes finales tras revisión visual con Edge headless en escritorio y móvil: se renombraron las burbujas decorativas del acceso a `.adorno` para evitar el choque con las burbujas del chat, se corrigió el texto de ayuda del modal de doctores y se fijaron los `step` de los horarios a horas exactas.

