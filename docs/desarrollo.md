# Desarrollo, reglas y pruebas

Esta página reúne la estructura del código, las reglas de negocio de las citas,
las medidas de seguridad y la estrategia de pruebas. La guía operativa del
agente está en [`AGENTS.md`](../AGENTS.md).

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
docs/                               # documentación y diagramas (SVG + PNG)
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
