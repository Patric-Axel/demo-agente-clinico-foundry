# Arquitectura

Dos vistas complementarias del mismo sistema: las **capas de la aplicación**
(cómo se organiza el código) y la **infraestructura** (qué recursos de Azure lo
sostienen). Los diagramas se versionan como SVG editable y PNG para
presentaciones en `docs/img/`.

## Sistema

![Arquitectura del sistema](img/arquitectura-sistema.svg)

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

## Infraestructura

![Arquitectura de infraestructura](img/arquitectura-infraestructura.svg)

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

## Documentos relacionados

- [Uso de la aplicación](uso.md)
- [Despliegue en Azure](despliegue.md)
- [Desarrollo, reglas y pruebas](desarrollo.md)
- [Cómo se usó la IA](como-use-la-ia.md)
- [Skills y MCP](skills.md)
