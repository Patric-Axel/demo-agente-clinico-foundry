# Alicia · Consultorio Psicológico

Demo de agente clínico para un consultorio psicológico sobre **Azure AI
Foundry** (Responses API + Function Calling). El proyecto tiene dos interfaces
que comparten la misma lógica de negocio:

- **Web** (Flask + Jinja + JavaScript sin build): experiencia cálida y
  responsive para pacientes y recepción.
- **Consola** (`app.py`): se mantiene intacta para demos y depuración.

Funcionalidades:

- Registro e inicio de sesión de pacientes.
- Recuperación de contraseña por correo con enlace de un solo uso (pacientes
  y recepción).
- Chat con Alicia para consultar doctores, horarios y gestionar citas.
- Reserva temporal de citas, confirmación y cancelación.
- Rol de **recepcionista** con panel web: pacientes, doctores, citas,
  cancelación, registro y actualización de especialistas.
- Las mismas reglas de negocio para web y consola.

## Requisitos

- Python 3.10 o superior.
- Dependencias: `pip install -r requirements.txt`
  (`Flask`, `openai`; `gunicorn` solo en Linux).
- Una cuenta de Azure AI Foundry con un modelo desplegado (solo para el chat).

## Configuración

Variables de entorno necesarias para el chat:

```text
FOUNDRY_ACCOUNT=nombre-de-tu-cuenta-foundry
FOUNDRY_MODEL=nombre-del-modelo
API_KEY_FOUNDRY=tu-api-key
```

El endpoint se construye como
`https://{FOUNDRY_ACCOUNT}.services.ai.azure.com/openai/v1`.

Variables de la web:

| Variable          | Uso                                                        |
|-------------------|------------------------------------------------------------|
| `SECRET_KEY`      | Firma las sesiones de Flask. Obligatoria en producción.    |
| `ENVIRONMENT`     | `production` exige `PUBLIC_BASE_URL` al arrancar.          |
| `DB_PATH`         | Ubicación de SQLite. Por defecto `consultorio.db`.         |
| `SQLITE_JOURNAL`  | `wal` (por defecto) o `delete` si el disco no soporta WAL. |
| `HTTPS`           | `1` para marcar la cookie de sesión como `Secure`.         |
| `PORT` / `HOST`   | Puerto y host de `python web.py`.                          |

Variables de correo y recuperación:

| Variable                       | Uso                                                          |
|--------------------------------|--------------------------------------------------------------|
| `PUBLIC_BASE_URL`              | URL pública de los enlaces. Obligatoria en producción.      |
| `SMTP_HOST`                    | Servidor SMTP. Sin él se activa el modo demo.                |
| `SMTP_PORT`                    | Puerto SMTP (587 por defecto).                               |
| `SMTP_USER`                    | Usuario SMTP (opcional si el servidor no pide login).        |
| `SMTP_PASSWORD`                | Contraseña SMTP.                                             |
| `SMTP_FROM`                    | Remitente del correo.                                        |
| `SMTP_STARTTLS`                | `1` para STARTTLS (por defecto).                             |
| `SMTP_SSL`                     | `1` para conexión SSL directa.                               |
| `RECUPERACION_TTL_MINUTOS`     | Vigencia del enlace (30 por defecto).                        |
| `RECUPERACION_MOSTRAR_ENLACE`  | `1`/`0` para mostrar el enlace en pantalla (solo modo demo).  |

Correo con Azure Communication Services (recomendado en App Service, donde el
SMTP saliente suele estar bloqueado):

| Variable                | Uso                                                          |
|-------------------------|--------------------------------------------------------------|
| `ACS_CONNECTION_STRING` | Connection string del recurso de Communication Services.     |
| `ACS_SENDER`            | Remitente verificado (`DoNotReply@<dominio>.azurecomm.net`). |

El orden de envío es **ACS → SMTP → modo demo**. Con ACS o SMTP configurados el
enlace de recuperación nunca se muestra en pantalla.

Base de conocimiento con Azure AI Search:

| Variable               | Uso                                                          |
|------------------------|--------------------------------------------------------------|
| `AZURE_SEARCH_ENDPOINT`| `https://<servicio>.search.windows.net`.                     |
| `AZURE_SEARCH_INDEX`   | Índice con políticas, servicios y perfiles de doctores.      |
| `AZURE_SEARCH_KEY`     | Query key del índice (nunca la admin key).                   |
| `AZURE_SEARCH_FILTER`  | Filtro OData opcional; por defecto `es_publico eq true`.     |

El índice solo contiene documentos públicos: no incluye historias clínicas ni
datos de pacientes.

Los PDFs fuente viven en `documents/`. Para crear el índice y cargarlos:

```bash
export AZURE_SEARCH_ADMIN_KEY="<admin key>"
python -m scripts.indexar_documentos --documentos documents --recrear
```

El script usa `pypdf` (incluido en `requirements-dev.txt`), crea el índice con
los campos `titulo`, `fragmento`, `fuente`, `tipo` y `es_publico`, y sube los
fragmentos. La app solo necesita la **query key**, nunca la admin key.

Ejemplo en PowerShell:

```powershell
$env:FOUNDRY_ACCOUNT = "mi-cuenta"
$env:FOUNDRY_MODEL = "mi-modelo"
$env:API_KEY_FOUNDRY = "mi-api-key"
$env:SECRET_KEY = "una-clave-larga-y-aleatoria"
python web.py
```

`.env` y `.env.example` son solo referencia (sintaxis `export` de bash): la
aplicación **no** los carga automáticamente.

Con `ENVIRONMENT=production` la app no arranca si falta `PUBLIC_BASE_URL`. En
desarrollo local se acepta el host de la petición solo si es `localhost`,
`127.0.0.1` o `::1`; nunca se confía en un `Host` público.

## Ejecutar

### Web

```bash
python web.py
```

Abre `http://127.0.0.1:5000`. La primera ejecución crea o migra la base,
siembra 10 doctores y la cuenta de recepción.

### Consola

```bash
python app.py
```

Comandos auxiliares:

```bash
python -m consultorio.datos.esquema              # crea/migra la base
python -m consultorio.herramientas.ver_registros # volcado local de datos
```

## Uso

### Pacientes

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

### Catálogo de especialistas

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

Si olvidaste tu contraseña, usa **¿Olvidaste tu contraseña?** en el login:
indica tu DNI y el correo registrado y abre el enlace recibido para crear una
nueva. El enlace vence en 30 minutos y solo puede usarse una vez. En la consola,
la opción **3) Recuperar contraseña** ofrece el mismo flujo.

### Recepcionista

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

## Estructura del proyecto

```text
app.py                              # consola: login y enrutado por rol
web.py                              # web: crea la app Flask (expone app)
Dockerfile                          # imagen para App Service / ACR
requirements.txt                    # dependencias
consultorio/
  datos/
    conexion.py                     # SQLite, DB_PATH, WAL y busy_timeout
    esquema.py                      # creación, migración y seed
  seguridad/
    passwords.py                    # PBKDF2-SHA256
    limite_intentos.py              # bloqueo de login en memoria
  notificaciones/
    correo.py                       # ACS, SMTP, modo demo y recuperación
  autenticacion/
    servicio.py                     # login unificado y registro de pacientes
    recuperacion.py                 # tokens de recuperación y reseteo
  dominio/
    citas.py                        # reglas de citas del paciente
    recepcion.py                    # servicios administrativos
  agente/
    cliente.py                      # cliente Foundry, Conversacion y bucle
    conocimiento.py                 # búsqueda en Azure AI Search (RAG)
    prompts.py                      # instrucciones de Alicia
    tools.py                        # tools cerradas sobre paciente_id
  interfaz/
    login.py                        # menú de sesión de consola
    chat.py                         # chat del paciente en consola
    admin.py                        # menú de la recepcionista en consola
    consola.py                      # utilidades de consola
  web/
    __init__.py                     # crear_app, CSRF, sesión y cabeceras
    sesion.py                       # decoradores de login/rol y CSRF
    auth.py                         # login, registro, recuperación y logout
    paciente.py                     # vista, chat, catálogo y API de doctores
    recepcion.py                    # panel y APIs administrativas
    plantillas/                     # Jinja: acceso, recuperación, chat y panel
    estaticos/                      # CSS cálido y JS sin build
  telemetria.py                     # Azure Monitor (OpenTelemetry), opcional
  herramientas/
    ver_registros.py                # volcado de depuración
tests/                              # suite con SQLite temporal
docs/img/                           # diagramas de arquitectura (SVG + PNG)
```

## Reglas de citas

- Atención de 08:00 a 18:00; las citas inician en horas exactas entre 08:00 y
  17:00.
- Cada sesión dura 45 minutos (la última empieza a las 17:00 y termina 17:45).
- Solo puede existir **una cita activa por fecha y hora en todo el consultorio**,
  aunque sea con otro doctor.
- Al reservar se crea una **reserva temporal de 5 minutos** (`reservado`).
- Si el paciente confirma dentro del plazo, pasa a `confirmado`.
- Si no confirma, expira (`expirado`) y el horario queda libre.
- Solo se pueden cancelar citas `confirmado`; al cancelar, el horario se libera.
- El paciente debe cancelar con al menos **24 horas de anticipación**. Si falta
  menos, el agente no cancela y lo deriva a recepción para que un asesor lo
  ayude a cancelar o reprogramar.
- La recepción sí puede cancelar una cita confirmada sin la restricción de 24
  horas.

### Horarios de doctores

- El horario debe usar horas exactas de `HH:MM` entre 08:00 y 18:00.
- La hora de fin debe ser posterior al inicio y permitir sesiones de al menos
  45 minutos.
- No se puede reducir o mover el horario de un doctor si deja citas activas
  futuras (`reservado` o `confirmado`) fuera del nuevo rango. Las citas
  canceladas, expiradas o pasadas no bloquean el cambio.

### Estados de una cita

| Estado      | Significado                                        |
|-------------|----------------------------------------------------|
| `reservado` | Retención temporal de 5 minutos                    |
| `confirmado`| Cita confirmada por el paciente                    |
| `cancelado` | Cita cancelada; el horario queda libre             |
| `expirado`  | La reserva temporal no se confirmó a tiempo        |

Las reservas expiradas se liberan de forma perezosa al consultar o reservar.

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

## Seguridad

- Contraseñas con PBKDF2-SHA256 (200 000 iteraciones + salt por usuario).
- Sesión firmada con `SECRET_KEY`, cookie `HttpOnly` y `SameSite=Lax`.
- Token CSRF en formularios y en la cabecera `X-CSRF-Token` de las APIs.
- Cabeceras `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`,
  `Permissions-Policy` y CSP.
- Decoradores de rol: el paciente no entra al panel y la recepcionista no usa el
  chat.
- La conversación del agente se guarda por sesión (`previous_response_id`).
- Recuperación con token aleatorio guardado como SHA-256, de un solo uso, con
  vencimiento configurable (`RECUPERACION_TTL_MINUTOS`) y límite de solicitudes.
- Respuesta genérica para no revelar si un DNI o correo está registrado.
- El enlace de recuperación solo se muestra en pantalla en modo demo; con
  `SMTP_HOST` configurado nunca se expone, aunque se defina
  `RECUPERACION_MOSTRAR_ENLACE=1`.
- Límite de 5 intentos de login fallidos por IP y DNI cada 15 minutos. El estado
  vive en memoria del proceso; en producción conviene Redis o `Flask-Limiter`
  para compartirlo entre workers.
- Los errores internos del agente se registran en el servidor y el usuario recibe
  un mensaje genérico.
- `Cache-Control: no-store` en login, registro, recuperación, panel y APIs para
  que el navegador no guarde tokens ni datos de sesión.
- Al restablecer la contraseña se cierra la sesión del dispositivo actual; las
  sesiones abiertas en otros dispositivos siguen vigentes hasta que expiren.

## Arquitectura

Dos vistas complementarias del mismo sistema: las **capas de la aplicación**
(cómo se organiza el código) y la **infraestructura** (qué recursos de Azure lo
sostienen). Los diagramas se versionan como SVG editable y PNG para
presentaciones en `docs/img/`.

### Sistema

![Arquitectura del sistema](docs/img/arquitectura-sistema.svg)

Flujo de una petición:

1. El navegador o la consola entran por **HTTPS** con cookie de sesión firmada.
2. Las capas **web** (autenticación, paciente, recepción, sesión) apoyan toda
   la lógica en los servicios de **dominio**, que no conocen Flask.
3. El chat pasa al **agente IA**: `Conversacion` habla con Foundry (Responses
   API), reenvía `tools` e `instructions` en cada ronda y resuelve hasta 6
   rondas de herramientas.
4. Las citas y los pacientes viven en **SQLite**; el correo de recuperación sale
   por **ACS Email** y el conocimiento se lee de **Azure AI Search**.
5. Las *tools* del agente escriben y leen citas siempre con el `paciente_id`
   cerrado desde la sesión, nunca desde el texto del modelo.

### Infraestructura

![Arquitectura de infraestructura](docs/img/arquitectura-infraestructura.svg)

### Recursos desplegados

Grupo de recursos `rg-clinica-labs-179622153931331` en **East US 2**, con una
sola instancia:

| Recurso | Nombre | Uso |
|---|---|---|
| App Service (Linux, plan B1) | `clinica-app-179622153931331` | Contenedor Flask con `gunicorn --workers 1 --threads 8` |
| Azure Container Registry | `acrclinica179622153931331` | Imágenes con etiqueta explícita (`consultorio-v1…v6`) |
| AI Foundry | proyecto del modelo `gpt-4o-mini` | Responses API y Function Calling del chat |
| Azure AI Search (Free) | índice público | Base de conocimiento RAG (texto `es.lucene`) |
| Storage Account | documentos públicos | Origen de los PDFs de la base de conocimiento |
| ACS Email | dominio verificado | Envío del enlace de recuperación de contraseña |
| Key Vault | `kvclinica179622153931331` | `SECRET_KEY`, `API_KEY_FOUNDRY`, `ACS_CONNECTION_STRING`, `AZURE_SEARCH_KEY`, `appinsights-connection-string` |
| Application Insights | `clinica-insights-179622153931331` | Peticiones, trazas, dependencias y latencia del chat |
| Log Analytics | `clinica-logs-179622153931331` | Workspace de Application Insights |

Los secretos se referencian como `@Microsoft.KeyVault(...)` y se resuelven con
la **identidad gestionada** de App Service; ningún secreto viaja en la imagen ni
en el repositorio.

## Despliegue en Azure

La demo usa App Service Linux con contenedor, ACR, SQLite en `/home/data`, ACS
Email y AI Search. El `Dockerfile` de la raíz construye la imagen y expone el
puerto 8000.

```bash
az acr build --registry <acr> --image consultorio:consultorio-v6 .

az webapp create -g <rg> -p <plan> -n <app> \
  --container-image-name <acr>.azurecr.io/consultorio:consultorio-v6 \
  --container-registry-url https://<acr>.azurecr.io \
  --container-registry-user <usuario> \
  --container-registry-password <clave>
```

> Usa siempre una etiqueta explícita (`consultorio-v6`, `consultorio-v7`…), no
> `latest`: así el despliegue es reproducible y se puede revertir.

Application settings mínimos:

| Variable | Valor |
|---|---|
| `WEBSITES_PORT` | `8000` |
| `WEBSITES_ENABLE_APP_SERVICE_STORAGE` | `true` |
| `DB_PATH` | `/home/data/consultorio.db` |
| `SQLITE_JOURNAL` | `delete` (Azure Files no soporta WAL de forma fiable) |
| `ENVIRONMENT` | `production` |
| `PUBLIC_BASE_URL` | `https://<app>.azurewebsites.net` |
| `SECRET_KEY` | Clave larga y aleatoria (referencia a Key Vault) |
| `HTTPS` | `1` |
| `TZ` | `America/Lima` |
| `FOUNDRY_ACCOUNT`, `FOUNDRY_MODEL`, `API_KEY_FOUNDRY` | Datos de Foundry |
| `ACS_CONNECTION_STRING`, `ACS_SENDER` | Correo de recuperación |
| `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_INDEX`, `AZURE_SEARCH_KEY` | Base de conocimiento |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Cadena de Application Insights (referencia a Key Vault) |
| `OTEL_SERVICE_NAME` | `consultorio` (nombre del servicio en Application Map) |

Activa **Always On** y configura el health check en `/health`. El contenedor
corre con **un solo worker** (`--workers 1 --threads 8`) porque el límite de
intentos de login y el journal de SQLite viven en el proceso. Para escalar a
varias instancias hay que mover ese estado a Redis y la base a Azure SQL o
PostgreSQL.

`/health` comprueba SQLite con `SELECT 1` y responde `200` o `503` sin exigir
login ni revelar el error.

La imagen incluye las fotos de `consultorio/web/estaticos/doctores/` y la
migración añade la columna `doctores.foto`. El relleno inicial de fotos solo
actúa donde la columna está vacía, así que no pisa una foto cambiada desde el
panel.

### Observabilidad

`consultorio/telemetria.py` configura **Azure Monitor + OpenTelemetry** cuando
existe `APPLICATIONINSIGHTS_CONNECTION_STRING`; sin ella la app arranca igual y
no importa el SDK. Como el contenedor Linux personalizado no recibe
instrumentación automática, la app:

- configura el distro `azure-monitor-opentelemetry` antes de crear Flask;
- **fuerza** la instrumentación de Flask con `skip_dep_check` (el auto
  instrumentado por entry points puede omitirse por conflictos);
- registra cada petición en `after_request` con `metodo`, `ruta`, `estado` y
  `duracion_ms`, y el chat deja `chat_atendido`/`chat_fallido` con su latencia.
  Nunca se registra el texto del paciente.

En Azure se consulta con `az monitor app-insights query`: cada petición queda
en `traces` como `peticion metodo=… ruta=… estado=… duracion_ms=…`, el chat en
`chat_atendido` (con longitud, nunca el texto) y las llamadas al modelo en
`dependencies`. También se recogen `customMetrics` y `performanceCounters`. La
cadena de conexión vive en Key Vault como `appinsights-connection-string`.

> El registro de acceso en `after_request` es la fuente fiable de latencia por
> petición: no depende de que el auto-instrumentado de Flask detecte el WSGI del
> contenedor. Por eso no se delega solo en la tabla `requests`.

### Base de conocimiento

1. Sube los PDFs a un contenedor privado de Blob Storage.
2. En Azure AI Search usa **Import and vectorize data** con un deployment de
   embeddings (`text-embedding-3-small`).
3. El índice necesita los campos `titulo`, `fragmento`, `fuente`, `tipo` y
   `es_publico` (booleano).
4. El agente los consulta con la herramienta `buscar_conocimiento` y cita la
   fuente. Si falta configuración, la herramienta responde con un error
   controlado y el chat sigue funcionando.

## Pruebas y calidad

```bash
python -m unittest discover -s tests -v
python -m ruff check .
python -m coverage run --source=consultorio -m unittest discover -s tests
python -m coverage report -m
```

Instala las herramientas de desarrollo con
`python -m pip install -r requirements-dev.txt`.

Las pruebas usan una base SQLite temporal y no llaman a Foundry ni a Azure. Cubren
reglas de citas, autenticación, recuperación de contraseña, servicios de recepción,
menú de consola, rutas web (login, roles, chat mockeado, filtros, cancelación,
doctores y catálogo), el bucle de herramientas del agente con un cliente falso
—se verifica que cada ronda reenvía `tools` e `instructions` sin salir a la
red—, la búsqueda en la base de conocimiento con un cliente falso, el envío por
ACS con dobles, la telemetría (sin SDK / con SDK simulado) y `/health` (200/503).

Son **249 pruebas**; el workflow `.github/workflows/ci.yml` ejecuta lint, pruebas
y cobertura (mínimo 80 %) en Python 3.10 y 3.13.

## Skills y MCP usados

Este demo se construyó con el agente de OpenCode apoyado en *skills* y en el
servidor **Azure MCP**. Lo que se usó de forma efectiva:

| Recurso | Tipo | Para qué |
|---|---|---|
| `appinsights-instrumentation` | Skill | Guía de instrumentación con Azure Monitor; se aplicaron sus referencias de Python (`azure-monitor-opentelemetry`) y buenas prácticas (configurar antes de crear la app, cadena por variable de entorno). |
| `azure-mcp` · `get_azure_bestpractices` | MCP (Azure) | Buenas prácticas de aplicaciones de IA al integrar Foundry y al preparar el despliegue. |
| `azure-mcp` (catálogo) | MCP (Azure) | Consulta del catálogo de operaciones de Azure (AKS, ACR, Advisor, App Config…) para localizar la operación adecuada. |
| Azure CLI (`az`) | Shell | Creación de recursos, builds en ACR, configuración de App Service, Key Vault y consultas a Application Insights. |

Las *skills* viven en el catálogo del agente (por ejemplo
`appinsights-instrumentation`, `azure-deploy`, `azure-ai`, `azure-storage`) y se
cargan solo cuando la tarea coincide con su descripción. El servidor
**azure-mcp** se invoca a través del entorno de ejecución del agente; no se
guardan credenciales en el repositorio.

## Notas

- La migración de bases anteriores es automática: añade columnas de login y de
  estado, y marca las citas existentes como `confirmado`.
- Si una base antigua tiene citas duplicadas en fecha y hora, el índice único no
  se puede crear y se muestra una advertencia.
- Un paciente creado antes del login (sin contraseña) puede activar su cuenta
  registrándose con su DNI. Es una decisión de demo.
- Sin `SMTP_HOST`, el correo de recuperación no se envía: se imprime en consola
  y el enlace se muestra en pantalla (modo demo). No lo uses así en producción.
- El reseteo cierra la sesión del navegador actual; no revoca sesiones abiertas
  en otros dispositivos.
- `ver_registros.py` muestra todos los datos, incluidas recepcionistas: úsalo
  solo en local.
