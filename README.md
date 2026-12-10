# Alicia · Consultorio Psicológico

Demo de agente clínico para un consultorio psicológico sobre **Azure AI
Foundry** (Responses API + Function Calling). Alicia conversa con los pacientes
para consultar especialistas, reservar, confirmar y cancelar citas, con una
**recepción** que administra todo desde la web.

El proyecto tiene dos interfaces que comparten la misma lógica de negocio:

- **Web** (Flask + Jinja + JavaScript sin build): experiencia cálida y
  responsive para pacientes y recepción.
- **Consola** (`app.py`): se mantiene intacta para demos y depuración.

## Funcionalidades

- Registro e inicio de sesión de pacientes.
- Recuperación de contraseña por correo con enlace de un solo uso.
- Chat con Alicia para consultar doctores, horarios y gestionar citas.
- Reserva temporal, confirmación y cancelación con reglas de negocio.
- Catálogo de especialistas con foto, búsqueda sin acentos, filtro por
  especialidad y paginación.
- Panel de recepción: pacientes, doctores, citas, cancelación y alta/edición de
  especialistas.
- Base de conocimiento pública (RAG) sobre políticas y servicios.
- Telemetría opcional con Application Insights.

## Stack

| Capa | Tecnología |
|---|---|
| Web | Flask, Jinja, CSS y JavaScript sin build |
| Agente | Azure AI Foundry (Responses API + Function Calling) |
| Conocimiento | Azure AI Search (solo documentos públicos) |
| Datos | SQLite (una instancia; sin scale-out) |
| Correo | Azure Communication Services Email o SMTP |
| Observabilidad | Azure Monitor + OpenTelemetry (opcional) |
| Contenedor | Docker + gunicorn, desplegado en App Service Linux |

## Requisitos

- Python 3.10 o superior.
- `pip install -r requirements.txt`
  (`Flask`, `openai`, `azure-communication-email`, `azure-search-documents`;
  `gunicorn` solo en Linux).
- Una cuenta de Azure AI Foundry con un modelo desplegado (solo para el chat).

## Inicio rápido

```bash
export FOUNDRY_ACCOUNT="mi-cuenta"
export FOUNDRY_MODEL="mi-modelo"
export API_KEY_FOUNDRY="mi-api-key"
export SECRET_KEY="una-clave-larga-y-aleatoria"
python web.py
```

Abre `http://127.0.0.1:5000`. La primera ejecución crea o migra la base,
siembra 10 doctores y la cuenta de recepción (`70000001` / `recepcion123`).

La consola se ejecuta con `python app.py`. `.env` y `.env.example` son solo
referencia (sintaxis `export`): la aplicación **no** los carga automáticamente.

## Mapa del proyecto

```text
app.py                  # consola: login y enrutado por rol
web.py                  # web: crea la app Flask (expone app)
consultorio/
  datos/                # SQLite, esquema y migraciones
  seguridad/            # PBKDF2 y límite de intentos
  notificaciones/       # ACS, SMTP y modo demo
  autenticacion/        # login y recuperación de contraseña
  dominio/              # reglas de citas y servicios de recepción
  agente/               # Foundry, tools, prompts y RAG
  interfaz/             # menús de consola
  web/                  # rutas, plantillas y estáticos
  telemetria.py         # Azure Monitor (OpenTelemetry), opcional
tests/                  # 249 pruebas con SQLite temporal
docs/                   # documentación y diagramas
```

## Documentación

| Documento | Contenido |
|---|---|
| [Arquitectura](docs/arquitectura.md) | Diagramas de sistema e infraestructura y recursos de Azure |
| [Uso](docs/uso.md) | Pacientes, catálogo, recuperación y panel de recepción |
| [Despliegue](docs/despliegue.md) | Variables, Key Vault, ACR, `/health` y observabilidad |
| [Desarrollo](docs/desarrollo.md) | Estructura, reglas de citas, seguridad y pruebas |
| [Cómo se usó la IA](docs/como-use-la-ia.md) | Herramientas, TDD/ODD/SDD, hooks, agents y MCP |
| [Skills y MCP](docs/skills.md) | Skills usadas y copia de `appinsights-instrumentation` |

## Pruebas

```bash
python -m unittest discover -s tests -v
python -m ruff check .
```

El workflow `.github/workflows/ci.yml` ejecuta lint, pruebas y cobertura
(mínimo 80 %) en Python 3.10 y 3.13. La suite cubre reglas de citas,
autenticación, recuperación, recepción, rutas web, catálogo, agente con cliente
falso, RAG, correo, telemetría y `/health`.

## Despliegue

El CI **valida pero no despliega**. La publicación en Azure es manual, con
etiquetas inmutables:

```bash
az acr build -r <acr> -t consultorio:consultorio-v7 .
az webapp config container set -g <rg> -n <app> \
  --container-image-name <acr>.azurecr.io/consultorio:consultorio-v7
az webapp restart -g <rg> -n <app>
```

Los detalles de App Service, Key Vault y Application Insights están en
[Despliegue](docs/despliegue.md).

## Notas

- Los datos de pacientes nunca se indexan ni se envían a la base de
  conocimiento.
- La app exige `PUBLIC_BASE_URL` cuando `ENVIRONMENT=production`.
- La migración de bases anteriores es automática e idempotente.
- `ver_registros.py` muestra todos los datos: úsalo solo en local.
