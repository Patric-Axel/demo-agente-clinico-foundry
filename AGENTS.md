# AGENTS.md

Demo de agente clínico (Consultorio Psicológico) sobre Azure AI Foundry Responses API + Function Calling.
Todo el código, el SQL, los prompts y los textos de usuario están en español; mantén esa convención.

## Comandos
- `python app.py` — login/registro + chat. Crea o migra la BD al iniciar.
- `python database.py` — crea/migra las tablas y siembra los 10 doctores.
- `python ver_registros.py` — volcado local de pacientes y citas; muestra todos los datos, solo para depuración.
- `python -m unittest discover -s tests -v` — suite de reglas de citas y autenticación con SQLite temporal; no llama a Foundry.
- No hay `requirements.txt` ni `pyproject.toml`: instala el SDK `openai` manualmente.

## Entorno
- Variables usadas: `FOUNDRY_ACCOUNT`, `FOUNDRY_MODEL`, `API_KEY_FOUNDRY`. El endpoint se construye como `https://{FOUNDRY_ACCOUNT}.services.ai.azure.com/openai/v1`.
- `.env` y `.env.example` usan sintaxis `export` (bash) y **no se cargan automáticamente** (no hay `load_dotenv`). Hay que exportarlas en la shell, o usar `$env:NOMBRE="..."` en PowerShell.
- El cliente OpenAI es perezoso: sin variables de entorno el login funciona, pero el chat falla con un mensaje claro.
- `DB_PATH` cambia la ubicación de SQLite (en App Service: `/home/data/consultorio.db`). `FOUNDRY_PROJECT` y `FOUNDRY_MODEL_VERSION` están en `.env` pero el código no las usa.

## Arquitectura
- `database.py`: esquema + migración idempotente (`PRAGMA table_info` + `ALTER TABLE`) y índice único parcial `(fecha, hora) WHERE estado IN ('reservado','confirmado')`.
- `auth_service.py`: registro y login por DNI con PBKDF2-SHA256 (200k iteraciones + salt por usuario).
- `clinica_service.py`: reglas de negocio. `RESERVA_TTL_MINUTOS = 5`, `HORAS_VALIDAS` 08:00–17:00, sesiones de 45 min y restricción global de horario.
- `tools.py`: `TOOLS` en formato Responses API (campos planos `type`/`name`/`parameters`) y `crear_funciones(paciente_id)`, que cierra el `paciente_id` en las lambdas.
- `app.py`: menú de login, sesión en memoria, hasta 6 rondas de herramientas por turno, estado de conversación con `previous_response_id`.

## Reglas que no se deben romper
- Toda operación de citas filtra por el `paciente_id` de la sesión. Nunca añadas tools que acepten `paciente_id` o `dni` desde el modelo.
- Los estados son `reservado` → `confirmado` → `cancelado`, y `reservado` → `expirado`. Las reservas expiradas se liberan de forma perezosa en `liberar_reservas_expiradas()`.
- Solo se pueden cancelar citas en estado `confirmado`.
- Fechas en `YYYY-MM-DD` y horas exactas `HH:MM` (08:00–17:00). Cada sesión dura 45 minutos y debe terminar dentro del horario del doctor y antes de las 18:00.
- `with obtener_conexion()` es un context manager real: hace commit/rollback y **cierra** la conexión. Úsalo siempre así.
- `reiniciar` limpia la conversación, no la sesión del usuario.

## Gotchas
- La migración marca las citas antiguas como `confirmado`. Si hay duplicados de `(fecha, hora)`, el índice único no se crea y se imprime una advertencia.
- Un paciente demo sin contraseña puede activar su cuenta registrándose con su DNI. Es intencional para la demo.
- `tests/test_reglas.py` reasigna `database.DB_PATH` en `setUp`; no compartas conexiones entre pruebas.
- `consultorio.db` y `__pycache__/` están gitignored; no los commitees.
