# Skills y MCP usados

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

## Skill: `appinsights-instrumentation`

- **Origen:** Microsoft · licencia MIT · versión 1.2.2.
- **Qué aporta:** patrones de instrumentación, configuración del SDK y
  referencias por plataforma (ASP.NET Core, Node.js, Python, Container Apps y
  auto-instrumentación), además de un ejemplo de Bicep.
- **Qué se aplicó en Alicia:**
  - `azure-monitor-opentelemetry` como distro de Azure Monitor.
  - Configurar la telemetría **antes** de crear la aplicación Flask.
  - Cadena de conexión por variable de entorno, nunca en el código.
  - Instrumentación explícita de Flask cuando la automática no detecta el WSGI.
- **Copia versionada:** [`docs/skills/appinsights-instrumentation/`](skills/appinsights-instrumentation/SKILL.md)
  incluye `SKILL.md`, `references/` (Python y SDK) y `LICENSE.txt`.

## Fuera de alcance

- No se usaron subagentes ni agentes personalizados.
- No se configuraron hooks (no existe `.opencode/`).
- No se cargaron skills de despliegue: el despliegue se resolvió con Azure CLI,
  `Dockerfile` propio y etiquetas inmutables en ACR.

## Documentos relacionados

- [Cómo se usó la IA](como-use-la-ia.md)
- [Despliegue en Azure](despliegue.md)
- [Arquitectura](arquitectura.md)
