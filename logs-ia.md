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

---

## Tarea 16

- **Fecha:** 2026-12-06
- **Detalle de la tarea:** Crear los recursos de Azure del plan aprobado, pidiendo autorización por bloque, y dejar registro en este archivo de **cada recurso creado, cada aprobación y cada cambio** respecto al plan.
- **Prompt inicial:** «aprobado y cada recurso registro de recurso y/o aprobacion o cambio incluirlo en @logs-ia.md».
- **Propuesta de la IA:** Mantener el archivo de bitácora al día con una ficha por recurso (comando, SKU, región, resultado, verificación y coste) y anotar cualquier desviación antes de continuar con el siguiente bloque.
- **Mi decisión:** Aprobado. Se registran a continuación la autorización del Bloque 1, su resultado y el del Bloque 2.

---

### Bitácora de recursos

#### R1 · Registro del proveedor `Microsoft.Communication`

- **Aprobación:** Bloque 1 autorizado («aprobado»).
- **Comando:** `az provider register -n Microsoft.Communication --wait`.
- **Resultado:** `Registered` (antes `NotRegistered`).
- **Verificación:** `az provider show -n Microsoft.Communication --query registrationState` → `Registered`.
- **Cambios:** ninguno.

#### R2 · Azure Container Registry

- **Aprobación:** Bloque 1.
- **Comando:** `az acr create -n acrclinica179622153931331 -g rg-clinica-labs-179622153931331 --sku Basic --admin-enabled true`.
- **Resultado:** `Succeeded`; login `acrclinica179622153931331.azurecr.io`; admin habilitado.
- **Verificación:** MCP `acr_registry_list` devuelve el registro en eastus2 con SKU Basic.
- **Coste:** ~US$ 5/mes.
- **Cambios:** ninguno.

#### R3 · Plan de App Service

- **Aprobación:** Bloque 1.
- **Comando:** `az appservice plan create -n clinica-plan-179622153931331 -g rg-clinica-labs-179622153931331 --is-linux --sku B1 --location eastus2`.
- **Resultado:** `Succeeded`; B1, Linux, eastus2, 1 worker.
- **Verificación:** MCP `group_resource_list` muestra `Microsoft.Web/serverFarms`.
- **Coste:** ~US$ 13/mes.
- **Cambios:** ninguno.

#### R4 · Cuenta de Storage y contenedor `documentos`

- **Aprobación:** Bloque 2 autorizado («aprobado»).
- **Comandos:** `az storage account create -n stclinica179622153931331 ... --allow-blob-public-access false --https-only true` y `az storage container create -n documentos --account-name stclinica179622153931331`.
- **Resultado:** `Succeeded`; Standard_LRS, StorageV2, TLS 1.2, blob público deshabilitado y HTTPS obligatorio. Contenedor `documentos` creado, sin acceso público.
- **Verificación:** `az storage container list` devuelve `documentos` con `publicAccess` nulo (privado).
- **Coste:** < US$ 1/mes.
- **Cambios:** ninguno.

#### R5 · Azure AI Search (Free)

- **Aprobación:** Bloque 2.
- **Comando:** `az search service create -n clinica-search-179622153931331 -g rg-clinica-labs-179622153931331 -l eastus2 --sku free`.
- **Resultado:** **Cambio de región.** eastus2 devolvió dos veces `InsufficientResourcesAvailable` («out of the resources required to provision new services»). Se creó en **East US** con el mismo nombre, SKU Free y endpoint `https://clinica-search-179622153931331.search.windows.net`.
- **Verificación:** `az search service create` devuelve `Succeeded` y el endpoint esperado.
- **Coste:** US$ 0 (Free: 50 MB, 3 índices, sin semantic ranker ni SLA).
- **Cambios:** región `eastus2` → `eastus`. El resto del plan no se ve afectado porque la app consume el servicio por HTTPS. Si en el futuro hay capacidad en eastus2, se puede recrear y reindexar.

#### R6 · Deployment de embeddings

- **Aprobación:** Bloque 2.
- **Comandos previos:** `az cognitiveservices account list-models` → `text-embedding-3-small`, formato OpenAI, versión `1`, SKUs Standard/GlobalStandard/DataZoneStandard.
- **Comando:** `az cognitiveservices account deployment create ... --model-version 1 --sku-name GlobalStandard --sku-capacity 50`.
- **Resultado:** `Succeeded`; GlobalStandard, capacidad 50, estado `Succeeded`.
- **Verificación:** MCP `foundry model_deployment_get` devuelve `kind: ADM`, `provisioningState: Succeeded`, `embeddings: true`, `embeddingsMaxInputs: 2048`, 50 req/10 s y 50 000 tokens/min.
- **Coste:** por token (centavos para el demo).
- **Cambios:** SKU `Standard` → `GlobalStandard`, coherente con el deployment de chat ya existente y sin restricción regional.

#### R7 · Azure Communication Services

- **Aprobación:** Bloque 3 autorizado («autorizado»).
- **Cambio previo:** se instaló la extensión `communication` de la CLI (1.14.0); el comando `az communication` no venía en la instalación base.
- **Comando:** `az communication create -n clinica-acs-179622153931331 -g rg-clinica-labs-179622153931331 --location global --data-location unitedstates`.
- **Resultado:** `Succeeded`; host `clinica-acs-179622153931331.unitedstates.communication.azure.com`.
- **Verificación:** `az communication show` devuelve `Succeeded` y el dominio enlazado.
- **Coste:** US$ 0 (sin número de teléfono).

#### R8 · Email Service y dominio gestionado

- **Aprobación:** Bloque 3.
- **Comandos:** `az communication email create ... --data-location unitedstates` y `az communication email domain create -n AzureManagedDomain ... --domain-management AzureManaged`.
- **Resultado:** `Succeeded`; dominio `c01f66c3-91aa-40a1-83ff-39ee06be85a6.azurecomm.net`; DKIM, DKIM2, DMARC, SPF y Domain en `Verified`.
- **Verificación:** `az communication email domain list` devuelve el dominio `Verified`.
- **Coste:** por correo (~US$ 0,25 / 1000); el dominio gestionado no tiene coste fijo.

#### R9 · Vinculación del dominio y credenciales

- **Aprobación:** Bloque 3.
- **Comando:** `az communication update ... --linked-domains "/subscriptions/.../domains/AzureManagedDomain"`.
- **Incidencia:** Git Bash convertía el ID que empieza con `/` en `C:/Program Files/Git/...` y Azure respondió `LinkedInvalidPropertyId`. Se resolvió con `MSYS_NO_PATHCONV=1`; queda documentado para futuras llamadas con IDs de recurso.
- **Resultado:** dominio enlazado (`Succeeded`).
- **Credenciales:** `ACS_CONNECTION_STRING` (177 caracteres) y `ACS_SENDER="DoNotReply@c01f66c3-...azurecomm.net"` escritos en `.env` (ignorado por git). **No se registra la clave en este archivo.**
- **Verificación de la app:** con esos valores, `correo.acs_configurado()` → `True`, `modo_demo()` → `False` y `mostrar_enlace_demo()` → `False`.
- **Pendiente:** el envío real de prueba se hará en el Bloque 5 (correo de destino fuera del repositorio).

---

## Tarea 17

- **Fecha:** 2026-12-06
- **Detalle de la tarea:** Cerrar dos decisiones antes del Bloque 4: (a) no activar Application Insights porque la Web App es un contenedor Linux personalizado y Python no tiene instrumentación automática; (b) dejar Azure Key Vault para el Bloque 6. Además, cambiar la etiqueta de la imagen a `consultorio-v1` (no `latest`) y construirla con ACR Tasks.
- **Prompt inicial:** «B si azure no lo soporta con python en un contenedor linux, mantenemos la opc B… lo dejamos para el bloque 6… lo mantenemos sin app insights» · «nombre de la imagen o etiqueta sera consultorio-v1 no latest y la ejecucion del dockerfile será con acr task. bloque 4 autorizado».
- **Propuesta de la IA:** Mantener monitorización con `/health`, `az webapp log tail` y métricas de plataforma. Key Vault como Bloque 6 opcional (referencias + identidad gestionada, sin cambios de código). Imagen `consultorio-v1` construida con `az acr build` (ACR Tasks, sin Docker local).
- **Mi decisión:** Aprobado. Bloque 4 autorizado con imagen `consultorio-v1`; App Insights descartado y Key Vault diferido al Bloque 6.

#### R10 · Imagen en ACR Tasks (`consultorio-v1`)

- **Aprobación:** Bloque 4 («bloque 4 autorizado»), con etiqueta `consultorio-v1` y build por ACR Tasks.
- **Comando:** `az acr build -r acrclinica179622153931331 -t consultorio:consultorio-v1 .`.
- **Resultado:** `Succeeded` (run `ch2`); repositorio `consultorio` con la etiqueta `consultorio-v1`.
- **Cambios e incidencias:**
  - El primer intento usó `-t consultorio-v1`, que en `az acr build` significa **repositorio** `consultorio-v1` con etiqueta `latest`. Se corrigió a `consultorio:consultorio-v1` y se borró el repositorio accidental con `az acr repository delete`.
  - La CLI de Windows abortó dos veces al **transmitir** los logs (`UnicodeEncodeError: 'charmap' codec`), aunque el build siguió en el servidor. Se verificó el avance con `az acr task list-runs`.
  - No se usa Docker local.

#### R11 · Web App con contenedor

- **Aprobación:** Bloque 4.
- **Comando:** `az webapp create -g ... -p clinica-plan-179622153931331 -n clinica-app-179622153931331 --deployment-container-image-name acrclinica.../consultorio:consultorio-v1` y `az webapp config container set` con credenciales **admin del ACR**.
- **Resultado:** `Running`; `https://clinica-app-179622153931331.azurewebsites.net`; `linuxFxVersion = DOCKER|acrclinica.../consultorio:consultorio-v1`.
- **Coste:** US$ 0 adicional (plan B1 ya existente).

#### R12 · Settings, siempre encendida, health check y HTTPS

- **Aprobación:** Bloque 4.
- **Settings (17):** `WEBSITES_PORT`, `WEBSITES_ENABLE_APP_SERVICE_STORAGE`, `DB_PATH=/home/data/consultorio.db`, `SQLITE_JOURNAL=delete`, `ENVIRONMENT=production`, `PUBLIC_BASE_URL`, `HTTPS=1`, `TZ`, `FOUNDRY_ACCOUNT`, `FOUNDRY_MODEL`, `API_KEY_FOUNDRY`, `SECRET_KEY`, `ACS_CONNECTION_STRING`, `ACS_SENDER` y las tres `DOCKER_REGISTRY_SERVER_*` del ACR. **Los valores secretos no se registran.**
- **Comandos:** `az webapp config set --always-on true`; health check con `az rest --method patch .../config/web` porque esta versión de la CLI ya no acepta `--health-check-path`; `az webapp update --https-only true`.
- **Resultado:** `alwaysOn=true`, `healthCheckPath=/health`, `httpsOnly=true`.
- **Verificación:** `https://.../health` → `200 {"status":"ok"}`; `/login` → `200` con `Cache-Control: no-store` y `X-Content-Type-Options: nosniff`; `http://.../health` → `301`.
- **Pendiente:** `AZURE_SEARCH_*` se añade en el Bloque 5.
- **Descartado:** Application Insights (decisión B) y Key Vault (Bloque 6).

---

## Tarea 18

- **Fecha:** 2026-12-07
- **Detalle de la tarea:** Ejecutar el Bloque 5 con los PDFs de `documents/`: crear el índice, cargar los documentos, conectar la app y correr los smoke tests del demo en Azure.
- **Prompt inicial:** «@documents/ utiliza esa ruta ahi están los documentos.» y «continuar».
- **Propuesta de la IA:** Índice de texto en español (sin vectores) con los campos que consume `buscar_conocimiento`; script `scripts/indexar_documentos.py` con `pypdf` para trocear por secciones (una política por fragmento, un perfil por doctor, un servicio por bloque); subida de los PDFs al contenedor privado; query key para la app; pruebas de extremo a extremo.
- **Mi decisión:** Aprobado y aplicado. Se usa la carpeta `documents/` (en inglés) tal como la indicó el usuario; `.dockerignore` ignora `documents/` para no hornear los PDFs en la imagen.

### Bitácora de recursos (continuación)

#### R13 · Índice de Azure AI Search

- **Comando:** `python -m scripts.indexar_documentos --recrear` con `AZURE_SEARCH_ADMIN_KEY`.
- **Resultado:** índice `clinica-documentos-179622153931331` creado con `id`, `titulo`, `fragmento` (analizador `es.lucene`), `fuente`, `tipo` y `es_publico`; **26 fragmentos** indexados (10 perfiles, 10 políticas + intro, 4 servicios + intro).
- **Verificación:** consultas REST y `buscar_conocimiento()` local devuelven el fragmento correcto para cancelación, perfiles y servicios.
- **Cambios:** ninguno; se eligió búsqueda por texto en lugar de vectores para que `buscar_conocimiento` funcione sin cambios de código. Free no incluye semantic ranker.

#### R14 · PDFs en Blob Storage

- **Comando:** `az storage blob upload-batch -d documentos -s documents --account-name stclinica179622153931331 --overwrite`.
- **Resultado:** `perfiles_profesionales.pdf` (6018 B), `politicas.pdf` (3576 B) y `servicios.pdf` (3300 B) en el contenedor privado `documentos`.
- **Verificación:** `az storage blob list` devuelve los tres objetos.

#### R15 · Query key y settings de búsqueda

- **Comando:** `az search query-key create --name consultorio-app` y `az webapp config appsettings set` con `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_INDEX` y `AZURE_SEARCH_KEY`.
- **Resultado:** 20 App Settings; la app usa la **query key** (52 caracteres), nunca la admin key. `.env` actualizado con los mismos valores (clave no registrada aquí).
- **Verificación:** `buscar_conocimiento()` contra el índice real devuelve `success=True` y cita `fuente`/`tipo`.

#### R16 · Smoke tests del demo

- **Health:** `GET /health` → `200 {"status":"ok"}`.
- **Registro y login:** alta de un paciente de prueba y redirección a `/paciente`; login correcto tras **reiniciar** la app (SQLite persiste en `/home/data`).
- **Chat con RAG:** «¿Cuál es la política de cancelación?» cita `politicas.pdf` y las 24 horas; «¿Quién es Ana Torres?» cita `perfiles_profesionales.pdf` y su horario 09:00–17:00.
- **Citas:** disponibilidad de Ana Torres para 2026-12-10, reserva a las 10:00 y confirmación. La cita apareció en recepción y se canceló desde el panel (estado `cancelado`).
- **Recepción:** login con `70000001` y panel `/recepcion` → `200`.
- **Correo directo ACS:** envío a la dirección de prueba con estado `Succeeded` (id `eeeb2471-...`); entrega pendiente de confirmación del usuario.
- **Hallazgo:** al confirmar la cita en un turno nuevo, el agente no recordaba el `cita_id`. Se añadió al prompt la regla de recuperarlo con `mis_citas` antes de confirmar o cancelar, sin inventar identificadores.

---

## Tarea 19

- **Fecha:** 2026-12-07
- **Detalle de la tarea:** Diagnosticar y corregir el fallo del workflow de GitHub Actions en la matriz de Python 3.10 (la de 3.13 pasaba).
- **Prompt inicial:** «tenemos este error al pasar el CI, en github-actions.»
- **Propuesta de la IA:** El run `47960687732` fallaba en el paso **Pruebas** solo en 3.10. Como los logs requieren permisos de administrador, se reprodujo el job en local con **Python 3.10.11** en un venv limpio. Causa: `coverage` 7.16 ya no instala `tomli` y, al leer `[tool.coverage]` de `pyproject.toml`, aborta en Python < 3.11 con «Can't read 'pyproject.toml' without TOML support». En 3.13 usa `tomllib` y por eso pasaba.
- **Mi decisión:** Aprobado y aplicado. Se añade `tomli>=2; python_version < "3.11"` a `requirements-dev.txt` y `--fail-under=80` al paso de cobertura (el umbral que ya documentaba el proyecto). Verificado en 3.10.11: 217 pruebas OK y cobertura 85 %. Queda anotado en los gotchas de `AGENTS.md`.

---

## Tarea 20

- **Fecha:** 2026-12-07
- **Detalle de la tarea:** Compactar la documentación sin sobrecargar `AGENTS.md` (máximo 120 líneas), ejecutar el **Bloque 6** (Key Vault + identidad gestionada + referencias) y desplegar la imagen `consultorio-v2` con el ajuste del prompt.
- **Prompt inicial:** «compacta y autorizo el bloque 6. además confirmo que el correo llegó a la bandeja de spam. por otro lado no sobrecargar más el @AGENTS.md: dejarlo solo con las líneas que tiene, con máximo 120 líneas en todo caso. al finalizar enviarme un resumen del proyecto.»
- **Propuesta de la IA:** Mantener `AGENTS.md` en 112 líneas añadiendo la nota de Key Vault dentro de una viñeta existente. Para el Bloque 6: crear `kvclinica179622153931331` con RBAC, guardar los cuatro secretos, asignar identidad gestionada a la Web App con **Key Vault Secrets User**, sustituir los valores por referencias `@Microsoft.KeyVault(...)` y reapuntar el contenedor a `consultorio:consultorio-v2`.
- **Mi decisión:** Aprobado y ejecutado. La imagen v2 ya está desplegada; `/health`, login, chat con RAG y recuperación funcionan con los secretos resueltos desde Key Vault.

### Bitácora de recursos (continuación)

#### R17 · Key Vault

- **Comando:** `az keyvault create -n kvclinica179622153931331 -g rg-clinica-labs-179622153931331 -l eastus2 --enable-rbac-authorization true --retention-days 90`.
- **Resultado:** `https://kvclinica179622153931331.vault.azure.net/`, RBAC activo, borrado suave 90 días, estado `Succeeded`.
- **Permisos:** «Key Vault Secrets Officer» al usuario firmante para poder cargar secretos.

#### R18 · Secretos

- **Comando:** cuatro `az keyvault secret set` con los valores de `.env`.
- **Resultado:** `secret-key`, `api-key-foundry`, `acs-connection-string` y `azure-search-key` creados; los valores no se registran en la bitácora.

#### R19 · Identidad gestionada

- **Comando:** `az webapp identity assign` + `az role assignment create` con «Key Vault Secrets User» sobre el vault.
- **Resultado:** principal `6d94ef37-86a5-42fe-80f4-8757bf3f8f6c` con lectura de secretos solo en ese vault.

#### R20 · Referencias y nueva imagen

- **Comando:** `az webapp config appsettings set` con `@Microsoft.KeyVault(VaultName=...;SecretName=...)` para los cuatro secretos; `az acr build -t consultorio:consultorio-v2` (run `ch3`, `Succeeded`) y `az webapp config container set` a la etiqueta v2.
- **Resultado:** 20 App Settings, cuatro de ellas referencias; la Web App sirve `consultorio:consultorio-v2`.

#### R21 · Verificación del Bloque 6

- **Health y login:** `200` en ambos tras el reinicio.
- **Chat con RAG:** la consulta sobre cancelación responde con las 24 horas y cita `politicas.pdf`; usa la API key de Foundry y la query key de Search resueltas desde Key Vault.
- **Sesión:** el login firma la cookie con el `SECRET_KEY` del vault.
- **Correo:** `/recuperar` responde el mensaje genérico, no muestra enlace en pantalla (ACS configurado) y no registra advertencias de envío; el usuario confirmó la recepción previa en spam.
- **CI:** commit `c09d85e` corrige la matriz 3.10 (`tomli`) y exige cobertura mínima de 80 %.

---

## Tarea 21

- **Fecha:** 2026-12-08
- **Detalle de la tarea:** Añadir al lado del chat del paciente un catálogo de doctores en tarjetas (foto, nombre y especialidad) con filtro por nombre y especialidad y paginación de 6; agregar el campo `foto` al registro del doctor. Los diagramas de arquitectura y la documentación de recursos quedan para después.
- **Prompt inicial:** «en la vista del paciente queremos tener un chat y al lado la sección de los doctores. para visualizar en tarjetas el nombre del doctor y su especialidad junto con su imagen, con un filtro y paginación por especialidad, nombre; las imágenes están en la carpeta `doctor_catalog_images/`; además ajustar el registro del doctor: agregarle el campo foto.»
- **Propuesta de la IA:** Copiar las 10 fotos ya normalizadas por nombre a `web/estaticos/doctores/` con slugs, añadir `doctores.foto` con migración y relleno *solo donde está vacía*, crear `catalogo_doctores()` con búsqueda sin acentos en Python y 6 por página, exponer `GET /api/doctores` para pacientes y montar un panel de dos columnas con tarjetas, debounce de 250 ms y paginación. En recepción, campo de foto opcional con vista previa y miniatura en la tabla.
- **Mi decisión:** Aprobado y ejecutado con paginación de 6 y foto opcional (iniciales como respaldo). Se validó el nombre del archivo (sin rutas, `jpg/jpeg/png/webp`, máx. 120) para evitar traversal. Suite en **244 pruebas OK**, ruff limpio y despliegue `consultorio-v3`.

### Bitácora de cambios

#### R22 · Fotos del catálogo

- **Comando:** copia de `doctor_catalog_images/0X_Nombre_Apellido.jpg` a `consultorio/web/estaticos/doctores/<nombre-apellido>.jpg` (10 archivos, 880 KB).
- **Resultado:** las imágenes viajan dentro de la imagen Docker (`COPY . .`) y se sirven desde `/estaticos/doctores/`.

#### R23 · Columna `foto` y migración

- **Cambio:** `_asegurar_columna(doctores, foto, TEXT)` + `_sembrar_fotos_iniciales()`, que actualiza solo filas con `foto` nula o vacía.
- **Verificación:** la BD local existente pasó de 10 filas sin foto a 10 con foto; el doctor 11 (Elena Ruiz) mantuvo `NULL`, como se esperaba.

#### R24 · Catálogo y API

- **Cambio:** `catalogo_doctores(consulta, especialidad, pagina, por_pagina)` en `dominio/citas.py` y `GET /api/doctores` con `@requiere_rol("paciente")`.
- **Verificación:** 10 doctores, 2 páginas de 6 y 4, filtro por especialidad, búsqueda «maria» → «María Flores» y página 99 ajustada a la última.

#### R25 · Interfaz

- **Cambio:** `chat.html` en dos columnas, `catalogo.js` (debounce, estados vacíos, `aria-live`, iniciales si falta la foto) y estilos nuevos. En recepción, campo de foto con vista previa y miniatura en la tabla; la consola pregunta la foto y acepta `-` para quitarla.
- **Verificación:** `/api/doctores` responde 401 sin sesión y 403 a la recepcionista; las fotos y `catalogo.js` se sirven con 200.

#### R26 · Miniatura en el panel de recepción

- **Hallazgo:** el panel mostraba las fotos del catálogo, pero la tabla de recepción no, porque `/api/recepcion/doctores` usa `listar_doctores()`, que no devolvía `foto`.
- **Cambio:** `listar_doctores()` incluye ahora `foto` (también la recibe la tool del agente, sin efectos) y la tabla pinta una miniatura de 34 px.
- **Verificación:** `/api/recepcion/doctores` devuelve 10 doctores con `foto`; la suite sigue en 244 pruebas.

---

## Tarea 22

- **Fecha:** 2026-12-09
- **Detalle de la tarea:** Cerrar el demo: activar **Application Insights**, documentar los *skills* y los **MCP** usados, y completar los dos diagramas de arquitectura (sistema e infraestructura) con su documentación de recursos en el `README.md`. Al final, push y cierre.
- **Prompt inicial:** «terminamos activando applications insights, documentamos los skills usados y los mcp usados. y tambien con lo pendiente, los 2 diagramas. realizo el push y damos por finalizado el demo».
- **Propuesta de la IA:** Crear un workspace de Log Analytics y un recurso de Application Insights; guardar la cadena de conexión en Key Vault y referenciarla desde App Service; añadir `consultorio/telemetria.py` con Azure Monitor/OpenTelemetry, forzar la instrumentación de Flask y registrar cada petición en `after_request` con latencia. Para los diagramas, hacer SVG a mano (para no deformar nombres) y exportar PNG con Chrome headless. Documentar skills/MCP y los recursos en el README.
- **Mi decisión:** Aprobado y ejecutado. La app envía a Application Insights trazas de acceso, dependencias (Foundry), métricas y contadores; los diagramas se versionan en `docs/img/` como SVG + PNG. Suite final en **249 pruebas**.

### Bitácora de cambios

#### R27 · Application Insights

- **Recursos:** workspace `clinica-logs-179622153931331` y componente `clinica-insights-179622153931331` (web), en `rg-clinica-labs-179622153931331`.
- **Secreto:** `appinsights-connection-string` en `kvclinica179622153931331`; App Service usa `APPLICATIONINSIGHTS_CONNECTION_STRING=@Microsoft.KeyVault(...)` y `OTEL_SERVICE_NAME=consultorio`.
- **Hallazgo:** el auto-instrumentado de Flask no generaba la tabla `requests` dentro del contenedor con gunicorn. Se fuerza `FlaskInstrumentor().instrument(skip_dep_check=True)` y, sobre todo, se registra cada petición en `after_request` como traza `peticion metodo=… ruta=… estado=… duracion_ms=…`.
- **Verificación:** en `traces` aparecen `/health`, `/login`, `/api/doctores`, `/api/chat` (7871 ms) y `chat_atendido duracion_ms=7865 longitud=31`; en `dependencies` las llamadas al modelo; también `customMetrics` y `performanceCounters`.

#### R28 · Diagramas de arquitectura

- **Archivos:** `docs/img/arquitectura-sistema.svg` y `docs/img/arquitectura-infraestructura.svg`, con su PNG exportado (2×) usando Chrome headless.
- **Contenido:** el de sistema muestra clientes → web → dominio → agente IA → servicios de Azure y los 5 flujos numerados; el de infraestructura muestra el grupo de recursos, App Service B1, ACR, Key Vault, Foundry, AI Search, Storage, ACS Email, Application Insights y Log Analytics.
- **Verificación:** revisión visual de ambos PNG; se corrigió el ruteo de flechas que cruzaban las cajas de ACR e IA.

#### R29 · Documentación

- **README:** nuevas secciones **Arquitectura** (sistema e infraestructura con imágenes), **Recursos desplegados** (tabla), **Observabilidad** y **Skills y MCP usados**; se actualizó la tabla de variables con Application Insights.
- **AGENTS.md:** se añadió `consultorio/telemetria.py`, la regla de privacidad de la telemetría y las variables de App Insights (114 líneas, bajo el máximo de 120).
- **Skills/MCP documentados:** skill `appinsights-instrumentation` (y sus referencias de Python), `azure-mcp` (`get_azure_bestpractices`), el catálogo de Azure MCP y Azure CLI.

---

## Tarea 23

- **Fecha:** 2026-12-08
- **Detalle de la tarea:** Ordenar el proyecto y la documentación sin tocar la versión desplegada: mantener **v6** y el proyecto Alicia cerrados, no modificar `AGENTS.md`, incorporar la skill usada y dividir el `README.md` (más de 300 líneas) en documentos temáticos. Añadir un documento sobre cómo se usó la IA, las herramientas, si se aplicó TDD/ODD/SDD, y el uso de hooks, agents y MCP.
- **Prompt inicial:** «mantendremos la v6 como está, vamos a mantener el cerrado el proyecto alicia por ahora. lo que nos queda es ordenar el proyecto y ordenar la documentación no vamos a tocar AGENTS.md, vas agregar la skill.md que usaste. vas a separar el readme ya que contiene mas de 300 lineas. y en ese archivo colocaremos cómo use la IA, las herramientas usadas, si use TDD, ODD Y SDD. si use hooks, agents, mcps».
- **Propuesta de la IA:** Dejar el `README.md` como página de entrada (qué es, funcionalidades, stack, inicio rápido, mapa y enlaces) y repartir el contenido en `docs/`: arquitectura, uso, despliegue, desarrollo, cómo se usó la IA y skills. Copiar la skill `appinsights-instrumentation` (MIT) a `docs/skills/`. No mover código ni modificar Azure.
- **Mi decisión:** Aprobado. **SDD = Spec-Driven Development** y el alcance es **solo documentación**. Sin build ni despliegue: `consultorio-v6` sigue intacta.

### Bitácora de cambios

#### R30 · README delgado

- **Cambio:** `README.md` pasó de 522 a **126 líneas**. Conserva intro, funcionalidades, stack, requisitos, inicio rápido, mapa del proyecto, enlaces y notas; el detalle vive en `docs/`.
- **Verificación:** todos los enlaces relativos apuntan a archivos existentes y los diagramas siguen en `docs/img/`.

#### R31 · Documentos temáticos

- **Archivos:** `docs/arquitectura.md` (diagramas, flujos y tabla de recursos), `docs/uso.md` (pacientes, catálogo, recuperación, recepción y diseño), `docs/despliegue.md` (variables, Key Vault, ACR, `/health` y observabilidad), `docs/desarrollo.md` (estructura, reglas de citas, seguridad y pruebas).
- **Contenido:** se movió sin reescribir la información técnica, ajustando rutas de imágenes a `img/`.

#### R32 · Cómo se usó la IA

- **Archivo:** `docs/como-use-la-ia.md`.
- **Contenido:** herramientas del agente, skill `appinsights-instrumentation`, MCP `azure-mcp`, ausencia de subagentes y hooks; **TDD** pragmático, **ODD** con resultados verificables y **SDD** (Spec-Driven) con `AGENTS.md` como especificación; límites encontrados (tabla `requests`, despliegue manual, persistencia de fotos).

#### R33 · Skill versionada

- **Archivo:** `docs/skills.md` y copia en `docs/skills/appinsights-instrumentation/` (`SKILL.md`, `references/`, `LICENSE.txt`; Microsoft, MIT, v1.2.2).
- **Motivo:** dejar en el repositorio la guía exacta que se usó para instrumentar Application Insights.

#### R34 · Orden y verificación

- **`.dockerignore`:** se añadió `docs/` para no incluir documentación ni diagramas en la imagen (no afecta a v6 ya desplegada).
- **Sin cambios:** código, pruebas, `AGENTS.md`, credenciales y Azure.
- **Verificación:** enlaces y estructura revisados; `ruff` y la suite se mantienen intactos.

---

## Tarea 24

- **Fecha:** 2026-12-08
- **Detalle de la tarea:** Guardar el cambio pendiente de `.gitignore` y fusionar la rama **`azure-final-v6`** en **`main`**, conservando todo el contenido de la rama final. La versión desplegada (`consultorio-v6`) no se toca.
- **Prompt inicial:** «primero fusionar la rama azure-final-v6 a main. mantener todo lo de la rama azure-final-v6» y «confirmado guardar los ultimos cambios».
- **Propuesta de la IA:** Commitear `.gitignore` en `azure-final-v6`; fusionar con `git merge --no-ff -X theirs` para resolver a favor de la rama final; verificar que `main` quede idéntico a `azure-final-v6`; ejecutar lint y suite; publicar `main` y comprobar el CI.
- **Mi decisión:** Aprobado y ejecutado. `main` quedó con el árbol idéntico a `azure-final-v6`, con lint limpio, **249 pruebas OK** y CI en verde.

### Bitácora de cambios

#### R35 · `.gitignore`

- **Cambio:** commit `74da523` (`chore: ignorar documents/ en git`), publicado en `azure-final-v6`.
- **Nota:** `documents/` ya estaba rastreado; la línea de `.gitignore` no destrackea los PDFs existentes.

#### R36 · Merge a `main`

- **Merge:** commit `5328304` (`merge: integrar azure-final-v6 en main`), con `--no-ff -X theirs`.
- **Verificación:** `git diff --name-status azure-final-v6 main` vacío y `ruff` + **249 pruebas OK**.
- **Publicación:** `main` empujado a `origin` (`49e566a..5328304`); CI del commit `5328304` en `completed success`.

---

## Tarea 25

- **Fecha:** 2026-12-08
- **Detalle de la tarea:** Corregir la telemetría para que Application Insights reciba la tabla `requests`, que seguía vacía aunque el resto de tablas sí llegaba. Sin construir ni desplegar una imagen nueva.
- **Prompt inicial:** «aprobado al finalizar realizar el push en la rama con mi autoria luego yo hare el PR manual a main desde github.»
- **Propuesta de la IA:** Instrumentar la **instancia** real de Flask con `FlaskInstrumentor().instrument_app(app)` al final de `crear_app()`; cubrirlo con pruebas (una de ellas con exportador en memoria) y documentarlo.
- **Mi decisión:** Aprobado. Se implementa, se prueba y se publica en `azure-final-v6` con mi autoría; el PR a `main` lo haré yo desde GitHub. **No** se construye ni se despliega nada sin nueva confirmación.

### Bitácora de cambios

#### R37 · Causa raíz

- **Diagnóstico:** `web.py` importa `consultorio.web` (y con él `flask.Flask`) antes de llamar a `configurar_telemetria()`. `instrument()` cambia `flask.Flask` por una subclase instrumentada, pero `crear_app()` usa la referencia capturada al importar, así que la app nace **sin** span de servidor.
- **Evidencia:** en 7 días, `requests` = 0 y `exceptions` = 0, mientras `traces` = 153, `dependencies` = 32, `performanceCounters` = 480 y `customMetrics` = 23; en las dependencias de Foundry se cumple `operation_Id == operation_ParentId` (traza raíz sin petición padre).
- **Descartado:** no era conexión, ni Key Vault, ni muestreo: el SDK sí exportaba.

#### R38 · Código

- **`consultorio/telemetria.py`:** nueva `instrumentar_app(app)`; solo actúa con `_ACTIVA`, es idempotente y un `try/except` evita que la telemetría tumbe el arranque. `_instrumentar_flask` comprueba `_is_instrumented_by_opentelemetry` para no repetir el aviso del distro.
- **`consultorio/web/__init__.py`:** `telemetria.instrumentar_app(app)` al final de `crear_app()`, con la instancia ya creada.
- **`web.py`:** solo se actualiza el comentario del arranque; el orden no cambia.
- **Sin cambios:** `AGENTS.md`, reglas de negocio, rutas, plantillas y esquema.

#### R39 · Pruebas y verificación

- **`tests/test_telemetria.py`:** 7 pruebas nuevas: sin telemetría no instrumenta, instrumenta la instancia recibida, un fallo no propaga, `crear_app` instrumenta su instancia, la clase se fuerza solo si el distro no lo hizo, y una prueba **real** con `InMemorySpanExporter` que exige **un solo** span `SERVER` para `/health`.
- **Verificación manual:** simulando el arranque de producción (mismo orden de imports que `web.py`, distro real y exportador en memoria) → `configurar_telemetria()=True`, app instrumentada, `/health` 200 y **1 span** `SERVER` `GET /health` con `http.status_code=200`; sin spans duplicados.
- **Limitación:** la tabla `requests` en Azure solo se puede confirmar tras desplegar la nueva imagen.

#### R40 · Documentación y validación

- **`docs/despliegue.md`:** se documenta la instrumentación por instancia, la consulta `requests | summarize n=count(), ultimo=max(timestamp)` y el log de acceso como respaldo.
- **`docs/como-use-la-ia.md`:** el límite de `requests` queda descrito con su causa y su corrección reales.
- **Resultado:** `ruff` limpio, **256 pruebas OK** y cobertura total **86 %**.
- **Pendiente:** construir `consultorio-v7`, repuntar la Web App y reiniciar **solo** con confirmación explícita; después comprobar `requests > 0` y la correlación de `dependencies` en el portal.

---

## Tarea 26

- **Fecha:** 2026-12-09
- **Detalle de la tarea:** Ejecutar el despliegue que quedó pendiente en la Tarea 25 (build de `consultorio-v7`, repunte de la Web App, reinicio) y cerrar la tarea con el resultado **real** de Application Insights, no con el de las pruebas locales.
- **Prompt inicial:** «ejecutar y cerrar la tarea 25 con el resultado real».
- **Propuesta de la IA:** Medir la línea base en producción, reconstruir `consultorio-v7` desde `HEAD` (`0ed25a2`), repuntar y reiniciar la Web App, validar `/health`, generar tráfico real (incluido un chat completo contra Foundry) y comprobar `requests` y la correlación `dependencies` → `requests`.
- **Mi decisión:** Aprobado y ejecutado. La tabla `requests` pasó de **0** a **21** eventos, y las dependencias de Foundry y AI Search ya cuelgan de la petición `POST /api/chat`.

### Bitácora de cambios

#### R41 · Línea base

- **Antes del despliegue:** `requests | summarize n=count(), ultimo=max(timestamp)` → `n=0`, `ultimo=null`, con `clinica-app` aún en `consultorio-v6`.
- **Lectura:** el fallo no era de cuota ni de muestreo; la app desplegada seguía sin span de servidor.

#### R42 · Build

- **Primer intento:** `az acr build -r acrclinica179622153931331 -t consultorio:consultorio-v7 .` abortó en el **cliente** con `UnicodeEncodeError: 'charmap' codec can't encode characters` al imprimir logs con acentos (consola Windows en cp1252). **No** fue un fallo del Dockerfile: el run `ch9` terminó `Succeeded` en Azure.
- **Reintento:** mismo comando con `PYTHONIOENCODING=utf-8` y `--no-logs` → run `cha`, `Succeeded` en 52 s.
- **Etiqueta:** `consultorio:consultorio-v7` → digest `sha256:9286e5f0…1f65ce9bfb75388e4`. Ya existía un run `ch8` (2026-12-09T04:33Z) posterior al commit del arreglo; se reconstruyó igualmente desde `HEAD` para que el digest corresponda al árbol limpio.

#### R43 · Despliegue y arranque

- **Repunte:** `az webapp config container set` → `linuxFxVersion = DOCKER|acrclinica179622153931331.azurecr.io/consultorio:consultorio-v7`.
- **Reinicio:** `az webapp restart`; estado `Running`.
- **Arranque:** `/health` → `200` con `{"status":"ok"}`. Los `.env`/app settings y Key Vault no se tocaron.

#### R44 · Resultado real en Application Insights

- **Peticiones:** `requests` → **21** eventos entre `00:42:46Z` y `00:46:46Z`, con `operation_ParentId` poblado en el 100 %.
- **Único `success=false`:** `GET /robots933456.txt` → `404` sobre `169.254.129.3:8000`, que es la sonda de la plataforma, no un fallo de la app.
- **Correlación cerrada:** la petición `POST /api/chat` (`id=20c46bd3eb6d0f78`, `operation_Id=886fa4fc…`) es el padre de `POST /openai/v1/responses` (→ `clinica-foundry-179622153931331.services.ai.azure.com`), `SearchClient.search` y `DocumentsOperations.search_post`, todas con `operation_Id=886fa4fc…` y `operation_ParentId=20c46bd3eb6d0f78`. Antes del arreglo esas dependencias tenían `operation_Id == operation_ParentId`.
- **Prueba funcional:** chat real por HTTP (registro, login y `/api/chat`) que devolvió `200` con respuesta del agente basada en la base de conocimiento, lo que además confirma que Foundry y AI Search siguen operativos tras el despliegue.
- **Dato de prueba:** se creó la cuenta `79999999` / `paciente.prueba.telemetria@example.com` en la BD de Azure solo para generar la traza. Queda registrada aquí por si se quiere borrar.

#### R45 · Documentación

- **`README.md` y `docs/despliegue.md`:** los comandos de ejemplo pasan de `consultorio-v6` a `consultorio-v7`, la etiqueta que corre de verdad.
- **`docs/despliegue.md`:** se sustituye `show-manifests` (obsoleto) por `acr manifest list-metadata` y se documenta el `UnicodeEncodeError` de Windows con la receta `PYTHONIOENCODING=utf-8` + `--no-logs` + `az acr task list-runs`.
- **Sin cambios:** código de la app, pruebas, `AGENTS.md` y variables de entorno.

#### R46 · Cierre

- **Tarea 25 cerrada** con verificación en producción: `requests > 0` y correlación de dependencias correcta.
- **Rollback disponible:** `consultorio-v6` sigue inmutable en ACR (`sha256:1af520cd…`); revertir es repuntar la etiqueta y reiniciar.
