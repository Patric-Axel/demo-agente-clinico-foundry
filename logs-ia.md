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
