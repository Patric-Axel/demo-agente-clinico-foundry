# AGENTS.md

Demo de agente clínico (Consultorio Psicológico) sobre Azure AI Foundry Responses API + Function Calling.
Todo el código, el SQL, los prompts y los textos de usuario están en español; mantén esa convención.

## Registro de instrucciones
- Cada instrucción del usuario debe registrarse como una nueva tarea numerada al final de `logs-ia.md`.
- Incluye fecha, detalle de la tarea, prompt inicial, propuesta de la IA y la decisión tomada. No omitas ajustes pequeños.
- Registra la tarea al completarla, antes de cerrar la respuesta.

## Comandos
- `python app.py` — login/registro y enrutado por rol: chat para pacientes, menú administrativo para recepcionistas. Crea o migra la BD al iniciar.
- `python -m consultorio.datos.esquema` — crea/migra las tablas, siembra los 10 doctores y la cuenta de recepción.
- `python -m consultorio.herramientas.ver_registros` — volcado local de pacientes, recepcionistas y citas; solo para depuración.
- `python -m unittest discover -s tests -v` — suite de reglas de citas, autenticación, servicios de recepción y menú administrativo con SQLite temporal; no llama a Foundry.
- No hay `requirements.txt` ni `pyproject.toml`: instala el SDK `openai` manualmente.

## Entorno
- Variables usadas: `FOUNDRY_ACCOUNT`, `FOUNDRY_MODEL`, `API_KEY_FOUNDRY`. El endpoint se construye como `https://{FOUNDRY_ACCOUNT}.services.ai.azure.com/openai/v1`.
- `.env` y `.env.example` usan sintaxis `export` (bash) y **no se cargan automáticamente** (no hay `load_dotenv`). Hay que exportarlas en la shell, o usar `$env:NOMBRE="..."` en PowerShell.
- El cliente OpenAI es perezoso: sin variables de entorno el login funciona, pero el chat falla con un mensaje claro.
- `DB_PATH` cambia la ubicación de SQLite (en App Service: `/home/data/consultorio.db`). `FOUNDRY_PROJECT` y `FOUNDRY_MODEL_VERSION` están en `.env` pero el código no las usa.
- Por defecto la BD se crea en la raíz del proyecto (`Path(__file__).parents[2] / "consultorio.db"`).

## Arquitectura
- `app.py`: punto de entrada. Carga el esquema, muestra el login y enruta según `usuario["rol"]`.
- `consultorio/datos/conexion.py`: `DB_PATH` y `obtener_conexion()` (context manager real con commit/rollback y cierre).
- `consultorio/datos/esquema.py`: esquema + migración idempotente (`PRAGMA table_info` + `ALTER TABLE`), índice único parcial `(fecha, hora) WHERE estado IN ('reservado','confirmado')` y seeds idempotentes de doctores y recepción.
- `consultorio/seguridad/passwords.py`: PBKDF2-SHA256 (200k iteraciones + salt por usuario).
- `consultorio/autenticacion/servicio.py`: login unificado por DNI; devuelve `rol` (`paciente` o `recepcionista`) y registro de pacientes con validaciones y colisiones de DNI/email.
- `consultorio/dominio/citas.py`: reglas de negocio del paciente. `RESERVA_TTL_MINUTOS = 5`, `HORAS_VALIDAS` 08:00–17:00, sesiones de 45 min y restricción global de horario.
- `consultorio/dominio/recepcion.py`: servicios administrativos: listar pacientes/citas, cancelar cualquier cita confirmada, registrar y actualizar doctores.
- `consultorio/agente/tools.py`: `TOOLS` en formato Responses API (campos planos `type`/`name`/`parameters`) y `crear_funciones(paciente_id)`, que cierra el `paciente_id` en las lambdas.
- `consultorio/agente/cliente.py`: cliente Foundry, bucle de hasta 6 rondas de herramientas y `previous_response_id`.
- `consultorio/agente/prompts.py`: instrucciones de Alicia.
- `consultorio/interfaz/login.py`: login/registro por consola.
- `consultorio/interfaz/chat.py`: sesión de chat del paciente.
- `consultorio/interfaz/admin.py`: menú administrativo de la recepcionista (sin chat).
- `consultorio/interfaz/consola.py`: `pausar()` para los menús.

## Reglas que no se deben romper
- Toda operación de citas del paciente filtra por el `paciente_id` de la sesión. Nunca añadas tools que acepten `paciente_id` o `dni` desde el modelo.
- La recepcionista no usa el chat ni tools del agente; opera desde `interfaz/admin.py` con los servicios de `dominio/recepcion.py`.
- En el menú de recepción, la cancelación reutiliza los mismos filtros del listado (`fecha`, `estado`, `doctor_id`, `dni`), muestra las coincidencias y solo permite elegir un `cita_id` de esos resultados.
- Los estados son `reservado` → `confirmado` → `cancelado`, y `reservado` → `expirado`. Las reservas expiradas se liberan de forma perezosa en `liberar_reservas_expiradas()`.
- Solo se pueden cancelar citas en estado `confirmado`. La cancelación de recepción es por `cita_id` y no se filtra por paciente.
- El paciente solo puede cancelar con al menos `CANCELACION_MINIMA_HORAS = 24` horas de anticipación. Si falta menos, `cancelar_cita` rechaza la operación y el agente debe derivarlo a recepción. La recepción sí puede cancelar sin esa restricción.
- Fechas en `YYYY-MM-DD` y horas exactas `HH:MM` (08:00–17:00 para citas; 08:00–18:00 para horarios de doctores). Cada sesión dura 45 minutos y debe terminar dentro del horario del doctor y antes de las 18:00.
- Al actualizar el horario de un doctor se rechaza el cambio si alguna cita activa futura (`reservado` o `confirmado`) queda fuera del nuevo rango. Canceladas, expiradas y pasadas no bloquean.
- El registro de pacientes rechaza el DNI y el email de la recepcionista precargada. La recepcionista no se autorregistra.
- `with obtener_conexion()` es un context manager real: hace commit/rollback y **cierra** la conexión. Úsalo siempre así.
- `reiniciar` limpia la conversación, no la sesión del usuario.

## Gotchas
- La migración marca las citas antiguas como `confirmado`. Si hay duplicados de `(fecha, hora)`, el índice único no se crea y se imprime una advertencia.
- Las pruebas reasignan `consultorio.datos.conexion.DB_PATH` en `setUp`; no compartas conexiones entre pruebas.
- El seed de recepción no sobreescribe datos existentes y se omite si el DNI ya pertenece a un paciente.
- Un paciente demo sin contraseña puede activar su cuenta registrándose con su DNI. Es intencional para la demo.
- `consultorio.db` y `__pycache__/` están gitignored; no los commitees.
