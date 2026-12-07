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

---

## Tarea 7

- **Fecha:** 2026-12-04
- **Detalle de la tarea:** Implementar la recuperación de contraseña por correo electrónico para pacientes y recepcionistas, con enlace de un solo uso, modo demo sin SMTP y paridad entre web y consola; mantener la revocación de sesión solo en el dispositivo actual y documentar la futura integración con Azure Communication Services.
- **Prompt inicial:** «estaba revisando el flujo del proyecto. Queremos implementar la recuperacion de contraseña y recuperacion por correo electronico.» · «aprobamos el plan, mantengamos la revocacion por sesion en el mismo dispositivo para no extender el alcance. deja documenta para posteriormente usar un proveedor de correo con api muy probablemente az communication services. solcita permiso para continuar en cada orden de implementacion.»
- **Propuesta de la IA:** Tabla `recuperaciones_password` con token SHA-256, TTL de 30 minutos, un solo uso, invalidación de tokens previos y límite de 3 solicitudes por cuenta cada 15 minutos; servicio `autenticacion/recuperacion.py` con respuesta genérica; módulo `notificaciones/correo.py` con SMTP y modo demo; rutas web `/recuperar` y `/recuperar/<token>` con CSRF; opción 3 del menú de consola; `session.clear()` al completar para revocar solo la sesión local; pruebas unitarias, web y de consola; documentación y nota para Azure Communication Services.
- **Mi decisión:** Aprobado y ejecutado por pasos con permiso explícito: (1) esquema, (2) correo y variables, (3) servicio, (4) rutas y plantillas, (5) consola, (6) aviso de éxito y (7) documentación/registro. Se mantuvo la revocación solo en el dispositivo actual y se dejó documentado que las sesiones de otros dispositivos siguen vigentes. Resultado: 178 pruebas en verde (129 previas + 49 nuevas).

---

## Tarea 8

- **Fecha:** 2026-12-04
- **Detalle de la tarea:** Ejecutar la suite completa, escanear el proyecto y entregar un análisis; después aplicar y documentar las mejoras detectadas: límite de intentos de login, errores internos genéricos, `Cache-Control: no-store`, TTL dinámico en la pantalla de recuperación y enlace demo solo cuando no hay SMTP.
- **Prompt inicial:** «si al final corre todos los test y da un escaneo al proyecto completo y brindame un analisis y resumen» · «aplicar y documentar.»
- **Propuesta de la IA:** El escaneo encontró 178 pruebas en verde y cinco ajustes acotados: (1) bloquear 5 intentos de login fallidos por IP+DNI durante 15 minutos con respuesta `429` y `Retry-After`; (2) no devolver `Detalle:` con la excepción del agente, registrarla en el servidor y responder un mensaje genérico; (3) añadir `Cache-Control: no-store` a login, registro, recuperación, panel y APIs; (4) renderizar el TTL real de `RECUPERACION_TTL_MINUTOS` en la plantilla; (5) impedir que `RECUPERACION_MOSTRAR_ENLACE=1` muestre el enlace si hay `SMTP_HOST`. Añadir pruebas de cada punto y actualizar README, AGENTS.md y este registro.
- **Mi decisión:** Aprobado y aplicado. Se creó `consultorio/seguridad/limite_intentos.py` (estado en memoria, reinicio en `tests/base_web.py`), se ajustaron `web/auth.py`, `web/paciente.py`, `web/__init__.py`, `notificaciones/correo.py`, `autenticacion/recuperacion.py` y `recuperar.html`, y se añadieron 4 pruebas. La suite completa quedó en **182 pruebas en verde**. Se documentó que el límite en memoria no se comparte entre workers y que en producción conviene Redis o `Flask-Limiter`.

---

## Tarea 9

- **Fecha:** 2026-12-05
- **Detalle de la tarea:** Corregir el bucle de herramientas del agente para que las rondas posteriores a la primera reenvíen `tools` e `instructions`, y validar argumentos que no sean un objeto JSON. Es la Fase 1 del plan aprobado.
- **Prompt inicial:** «corrija el bucle del agente, añada pruebas y registre la Tarea 9. antes de implementar explicar el plan para implementar el paso a paso» · «aprobado».
- **Propuesta de la IA:** `previous_response_id` no hereda `tools` ni `instructions`; cada petición debe incluirlos. Se extrajo `instrucciones`, se reenviaron `tools=TOOLS` e `instructions=instrucciones` en cada ronda y se añadió un error controlado cuando `json.loads` devuelve una lista o un escalar en lugar de un objeto.
- **Mi decisión:** Aprobado y aplicado. Cambios en `consultorio/agente/cliente.py`; se mantienen el límite de 6 rondas y la actualización final de `ultima_respuesta_id`.

---

## Tarea 10

- **Fecha:** 2026-12-05
- **Detalle de la tarea:** Añadir pruebas del cliente del agente con un doble que simule varias rondas encadenadas, sin red ni Foundry. Es la Fase 2 del plan aprobado.
- **Prompt inicial:** «aprobado» (Fase 2: pruebas con cliente falso).
- **Propuesta de la IA:** Nuevo `tests/test_agente_cliente.py` con `ClienteFalso`, `RespuestaFalsa` y parches de `obtener_cliente`/`crear_funciones`. Casos: petición inicial, reutilización de hilo, dos rondas `consultar_disponibilidad` → `reservar_cita`, varias llamadas en una respuesta, JSON inválido, argumentos no-objeto, herramienta desconocida, excepción de herramienta y tope de 6 rondas.
- **Mi decisión:** Aprobado y aplicado. Son 9 pruebas nuevas; verifican explícitamente que cada ronda conserva `tools` e `instructions` y que la conversación no depende de `FOUNDRY_*` ni de una BD real.

---

## Tarea 11

- **Fecha:** 2026-12-05
- **Detalle de la tarea:** Exigir `PUBLIC_BASE_URL` en producción y dejar de confiar en la cabecera `Host` para armar el enlace de recuperación. Es la Fase 3 del plan aprobado.
- **Prompt inicial:** «aprobado» (Fase 3: exigir `PUBLIC_BASE_URL` en producción).
- **Propuesta de la IA:** `ENVIRONMENT=production` hace fallar el arranque si falta `PUBLIC_BASE_URL`. En `web/auth.py`, `_base_url()` acepta el Host solo si es `localhost`, `127.0.0.1` o `::1`; en caso contrario registra el error y la ruta responde `503` con un mensaje genérico. Se añadieron 4 pruebas en `test_web_recuperacion.py` y 4 en el nuevo `test_web_configuracion.py`.
- **Mi decisión:** Aprobado y aplicado. Se documentó `ENVIRONMENT` en `README.md`, `AGENTS.md` y `.env.example`.

---

## Tarea 12

- **Fecha:** 2026-12-05
- **Detalle de la tarea:** Incorporar lint, cobertura y CI: `pyproject.toml`, `requirements-dev.txt`, `ruff` y workflow de GitHub Actions. Es la Fase 4 del plan aprobado.
- **Prompt inicial:** «aprobado» (Fase 4: CI, pyproject, linter y cobertura).
- **Propuesta de la IA:** Ruff con 79 columnas y reglas `E,F,W,I,B,UP`; cobertura sobre `consultorio` con umbral 80 %; CI en Python 3.10 y 3.13 que ejecuta lint, suite y reporte. Corregir las 36 líneas largas, ordenar 11 bloques de imports y eliminar un import sin uso.
- **Mi decisión:** Aprobado y aplicado. `python -m ruff check .` queda limpio; la cobertura medida es **85 %** y `.github/workflows/ci.yml` deja el umbral en 80 %.

---

## Tarea 13

- **Fecha:** 2026-12-05
- **Detalle de la tarea:** Actualizar la documentación con el nuevo flujo del agente, la exigencia de `PUBLIC_BASE_URL`, los comandos de lint/cobertura y el CI. Es la Fase 5 del plan aprobado.
- **Prompt inicial:** «aprobado» (Fase 5: documentación).
- **Propuesta de la IA:** Añadir `ENVIRONMENT` y la obligación de `PUBLIC_BASE_URL` en `README.md` y `.env.example`; documentar en `AGENTS.md` que cada ronda reenvía tools/instructions, que producción exige URL pública y los comandos `ruff`/`coverage`.
- **Mi decisión:** Aprobado y aplicado. Queda documentado que el fallback al Host solo sirve para loopback y que el bucle del agente no debe perder `tools`/`instructions`.

---

## Tarea 14

- **Fecha:** 2026-12-05
- **Detalle de la tarea:** Verificación final de la rama `fix/agent-loop-calidad`: suite completa, lint y cobertura. Es la Fase 6 del plan aprobado.
- **Prompt inicial:** «aprobado» (Fase 6: verificación final).
- **Propuesta de la IA:** Ejecutar `python -m unittest discover -s tests -v`, `python -m ruff check .` y `python -m coverage report -m`; revisar el árbol de trabajo y dejar los cambios sin commitear para revisión.
- **Mi decisión:** Aprobado y aplicado. Resultado: **199 pruebas en verde** (182 previas + 17 nuevas), ruff sin hallazgos y cobertura total del **85 %**. Los cambios quedan en la rama `fix/agent-loop-calidad`, sin commit, a la espera de revisión.


---

## Tarea 15

- **Fecha:** 2026-12-06
- **Detalle de la tarea:** Ejecutar el plan de despliegue en Azure aprobado. Etapa 1: preparar el código para el contenedor y el demo (Dockerfile, `.dockerignore`, `/health`, adaptador de ACS Email, base de conocimiento con Azure AI Search y tool `buscar_conocimiento`), con pruebas, sin crear todavía recursos en Azure.
- **Prompt inicial:** «realizar el plan aprobado y pedir mi revision y autorización para continuar al siguiente recurso.»
- **Propuesta de la IA:** Rama `feature/azure-demo`. Añadir `Dockerfile` (`python:3.12-slim`, puerto 8000, gunicorn `--workers 1 --threads 8`) y `.dockerignore`. En `correo.py`, enviar por **ACS → SMTP → modo demo** con importación perezosa del SDK. Crear `consultorio/agente/conocimiento.py` (`buscar_conocimiento` sobre AI Search, con filtro `es_publico eq true` y errores controlados), registrar la tool y ampliar el prompt. Añadir `/health` con `SELECT 1`. Actualizar dependencias, `.env.example`, `README.md` y `AGENTS.md`. Nuevas pruebas: `test_web_salud.py`, `test_agente_conocimiento.py`, casos ACS en `test_correo.py` y `tests/base_entorno.py` para aislar el modo demo.
- **Mi decisión:** Aprobado y aplicado. `ruff` limpio y **216 pruebas en verde** con cobertura del **85 %**. Los recursos de Azure se crean en las siguientes etapas, pidiendo revisión y autorización antes de cada uno.
