# Despliegue y configuración

La demo usa App Service Linux con contenedor, ACR, SQLite en `/home/data`, ACS
Email y AI Search. El `Dockerfile` de la raíz construye la imagen y expone el
puerto 8000.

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

## Despliegue en Azure

```bash
az acr build --registry <acr> --image consultorio:consultorio-v7 .

az webapp create -g <rg> -p <plan> -n <app> \
  --container-image-name <acr>.azurecr.io/consultorio:consultorio-v7 \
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

### Etiquetas y digests en ACR

Cada `az acr build` crea un manifiesto inmutable con su propio digest
(`sha256:…`). La etiqueta (`consultorio-v7`) es solo un alias; por eso el
repositorio muestra una etiqueta y un digest por versión, y no es un error.

```bash
# etiquetas publicadas
az acr repository show-tags -n <acr> --repository consultorio -o table

# digest de cada versión
az acr manifest list-metadata -r <acr> --name consultorio \
  --query "[].{tags:tags, digest:digest, creado:createdTime}" -o table
```

> En Windows, `az acr build` puede abortar **en el cliente** con
> `UnicodeEncodeError: 'charmap' codec can't encode…` al imprimir los logs con
> acentos. El build en Azure sigue su curso; para evitarlo usa
> `PYTHONIOENCODING=utf-8` y/o `--no-logs`, y comprueba el resultado con
> `az acr task list-runs -r <acr> --top 3`.

Para volver a una versión anterior basta con apuntar la Web App a su etiqueta
(o a su digest) y reiniciar.

## Observabilidad

`consultorio/telemetria.py` configura **Azure Monitor + OpenTelemetry** cuando
existe `APPLICATIONINSIGHTS_CONNECTION_STRING`; sin ella la app arranca igual y
no importa el SDK. Como el contenedor Linux personalizado no recibe
instrumentación automática, la app:

- configura el distro `azure-monitor-opentelemetry` antes de crear Flask;
- **fuerza** la instrumentación de Flask con `skip_dep_check` (el auto
  instrumentado por entry points puede omitirse por conflictos);
- instrumenta la **instancia** con `FlaskInstrumentor().instrument_app(app)` al
  final de `crear_app()`. `instrument()` sustituye `flask.Flask` por una
  subclase, pero `consultorio.web` ya capturó la clase original al importarse:
  sin este paso no se generaba el span de servidor y la tabla `requests`
  quedaba vacía;
- registra cada petición en `after_request` con `metodo`, `ruta`, `estado` y
  `duracion_ms`, y el chat deja `chat_atendido`/`chat_fallido` con su latencia.
  Nunca se registra el texto del paciente.

En Azure se consulta con `az monitor app-insights query`: cada petición aparece
en `requests` (con `duration`, `resultCode` y `url`), su log de acceso en
`traces` como `peticion metodo=… ruta=… estado=… duracion_ms=…`, el chat en
`chat_atendido` (con longitud, nunca el texto) y las llamadas al modelo en
`dependencies`, correlacionadas por el mismo `operation_Id`. También se recogen
`customMetrics` y `performanceCounters`. La cadena de conexión vive en Key Vault
como `appinsights-connection-string`.

> Las vistas Overview, Performance y Failures del portal se alimentan de
> `requests`; tras cada despliegue conviene comprobar que llega:
>
> ```kusto
> requests | summarize n=count(), ultimo=max(timestamp)
> ```
>
> El registro de acceso en `after_request` sigue siendo el respaldo: si el span
> de servidor no se generara, la latencia por petición continuaría en `traces`.

## Base de conocimiento

1. Sube los PDFs a un contenedor privado de Blob Storage.
2. En Azure AI Search usa **Import and vectorize data** con un deployment de
   embeddings (`text-embedding-3-small`).
3. El índice necesita los campos `titulo`, `fragmento`, `fuente`, `tipo` y
   `es_publico` (booleano).
4. El agente los consulta con la herramienta `buscar_conocimiento` y cita la
   fuente. Si falta configuración, la herramienta responde con un error
   controlado y el chat sigue funcionando.

## Documentos relacionados

- [Arquitectura](arquitectura.md)
- [Uso de la aplicación](uso.md)
- [Desarrollo, reglas y pruebas](desarrollo.md)
