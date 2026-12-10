# Cómo se usó la IA

Este proyecto se construyó con **OpenCode** como agente de codificación
(DeepSeek V4.1 Flash Free) y Azure CLI como ejecutor de la infraestructura. La
IA no trabajó sola: cada cambio se contrastó con el código existente, con
pruebas automáticas y con verificación en Azure. Este documento describe con
honestidad qué se usó, qué no se usó y qué metodologías se aplicaron.

## Herramientas del agente

| Herramienta | Uso real |
|---|---|
| `read`, `grep`, `glob` | Leer el código, localizar símbolos y rutas, revisar el `README` antes de dividirlo. |
| `edit`, `write` | Cambios quirúrgicos y creación de módulos, plantillas, estilos y documentos. |
| `shell` | `git`, `ruff`, `unittest`, `coverage`, Azure CLI y render de SVG con Chrome headless. |
| `skill` | Carga de la skill de instrumentación de Application Insights. |
| `question` | Decisiones de alcance presentadas al usuario antes de implementar. |
| Code Mode (`execute`) | Composición de llamadas al servidor Azure MCP. |

El agente no ejecutó código de negocio contra Foundry en las pruebas: el chat se
prueba con un cliente falso y la telemetría con un SDK simulado.

## Skills

Se usó **una skill**:

- `appinsights-instrumentation` (Microsoft, MIT, v1.2.2): guía de
  instrumentación con Azure Monitor. De sus referencias de Python se tomaron
  `azure-monitor-opentelemetry`, la configuración del distro antes de crear la
  app y el uso de una variable de entorno para la cadena de conexión. El
  procedimiento concreto está en [skills.md](skills.md) y la copia de la skill
  en [`docs/skills/appinsights-instrumentation/`](skills/appinsights-instrumentation/SKILL.md).

No se cargaron skills de despliegue (`azure-deploy`) ni de preparación
(`azure-prepare`): el despliegue se resolvió con Azure CLI y el `Dockerfile`
propio, y las decisiones de infraestructura se tomaron contra el alcance del
demo (una instancia, SQLite, AI Search Free).

## MCP

Se configuró **un servidor MCP** en `opencode.json`:

- **`azure-mcp`** (`@azure/mcp`), con `AzureCliCredential`, suscripción y tenant
  del demo. Se usaron:
  - `get_azure_bestpractices`: buenas prácticas de aplicaciones de IA al
    integrar Foundry y al preparar el despliegue.
  - El catálogo de operaciones de Azure (AKS, ACR, Advisor, App Config…) para
    localizar la operación adecuada antes de llamar a la CLI.

Los secretos nunca estuvieron en el repositorio: viven en Key Vault y App
Service los resuelve con identidad gestionada.

## Agents

**No se usaron subagentes ni agentes personalizados.** Todo el trabajo lo hizo
el agente principal de OpenCode en una sola sesión, con el usuario tomando las
decisiones de alcance (por ejemplo: mantener la v6, no automatizar el
despliegue, no tocar `AGENTS.md`, solo reorganizar documentación).

## Hooks

**No se configuraron hooks.** No existe la carpeta `.opencode/` ni scripts de
hook en el proyecto. La repetición de tareas (lint, pruebas, cobertura) se apoya
en el workflow de CI, no en hooks locales.

## Metodologías

### TDD (Test-Driven Development) — pragmático

No se siguió el ciclo estricto *red → green → refactor*. Se aplicó TDD de forma
pragmática:

- Cada funcionalidad nueva llegó con pruebas: catálogo y paginación, campo
  `foto`, recuperación de contraseña, límite de intentos, CSRF, `/health`,
  bucle del agente y telemetría.
- Las pruebas usan SQLite temporal y clientes falsos: no tocan Foundry, ACS ni
  Azure Search.
- El CI exige `ruff` limpio y cobertura **≥ 80 %** en Python 3.10 y 3.13.
- La suite cerró con **249 pruebas**.

### ODD (Outcome-Driven Development) — resultados verificables

Cada entrega se validó contra un resultado observable, no contra «el código
compila»:

| Resultado esperado | Verificación |
|---|---|
| El catálogo filtra y pagina | `/api/doctores?q=maria`, `?pagina=2`, conteo 6+4 |
| El chat responde y cita fuentes | respuestas con `politicas.pdf` y horarios del consultorio |
| La recepción opera sin chat | login `70000001`, panel y APIs administrativas |
| La app está sana en Azure | `/health` 200 y tráfico real |
| La observabilidad funciona | `traces`, `dependencies`, `customMetrics` en App Insights |
| Los roles se respetan | 403/redirección al cruzar paciente ↔ recepción |

### SDD (Spec-Driven Development)

`AGENTS.md` actuó como **especificación viva**: reglas de negocio, arquitectura,
variables de entorno, prohibiciones (nunca aceptar `paciente_id` desde el
modelo, nunca indexar datos de pacientes) y *gotchas*. La implementación se
contrastó contra esa especificación en cada cambio, y la especificación se
actualizó cuando cambió el sistema (por ejemplo, al añadir `telemetria.py`).

El flujo fue: **especificación → cambio pequeño → pruebas → verificación en
Azure → actualización de la especificación y del registro** (`logs-ia.md`).

## Trazabilidad

Cada instrucción del usuario quedó registrada en
[`logs-ia.md`](../logs-ia.md) como una tarea numerada, con fecha, prompt
inicial, propuesta de la IA y decisión tomada. Ese registro es la fuente para
reconstruir cómo se llegó al resultado final.

## Límites encontrados

- **Tabla `requests` vacía con gunicorn**: `FlaskInstrumentor().instrument()`
  sustituye la clase `flask.Flask`, pero `consultorio.web` ya había capturado la
  clase original al importarse, así que no se generaba el span de servidor. Se
  corrigió instrumentando la instancia concreta al final de `crear_app()`; el
  registro de `after_request` se mantiene como respaldo en `traces`.
- **Despliegue manual**: el CI valida (lint, pruebas, cobertura) pero no
  despliega. La publicación en Azure se hace con `az acr build` y
  `az webapp config container set`, con etiquetas inmutables.
- **Persistencia de fotos**: las imágenes viajan en la imagen Docker; una foto
  subida desde el navegador requeriría almacenamiento persistente, que quedó
  fuera del alcance de esta versión.
