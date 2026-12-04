# Agente clínico con login, citas y recepción

Demo de agente conversacional para un consultorio psicológico sobre Azure AI
Foundry (Responses API + Function Calling). Incluye:

- Registro e inicio de sesión de pacientes.
- Reserva temporal de citas, confirmación y cancelación.
- Consulta de datos y citas propias del paciente.
- Rol de **recepcionista** precargado, con un menú administrativo de consola:
  listar pacientes, doctores y citas, cancelar citas, registrar y actualizar
  doctores.

## Requisitos

- Python 3.10 o superior.
- SDK de OpenAI: `pip install openai`.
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

Ejemplo en PowerShell:

```powershell
$env:FOUNDRY_ACCOUNT = "mi-cuenta"
$env:FOUNDRY_MODEL = "mi-modelo"
$env:API_KEY_FOUNDRY = "mi-api-key"
python app.py
```

`.env` y `.env.example` son solo referencia (sintaxis `export` de bash): la
aplicación **no** los carga automáticamente.

Opcional, para cambiar la ubicación de SQLite (por ejemplo en Azure App Service):

```text
DB_PATH=/home/data/consultorio.db
```

## Ejecutar

```bash
python app.py
```

La primera ejecución crea o migra `consultorio.db`, siembra 10 doctores y crea
la cuenta de recepción si no existe.

Comandos auxiliares:

```bash
python -m consultorio.datos.esquema              # crea/migra la base
python -m consultorio.herramientas.ver_registros # volcado local de datos
```

## Uso

### Pacientes

1. Elige `2) Registrarse` y crea la cuenta con DNI, nombre, teléfono, email y
   contraseña (mínimo 8 caracteres).
2. Inicia sesión con **DNI + contraseña**.
3. Conversa con Alicia: pide doctores, consulta horarios, reserva, confirma,
   cancela o revisa tus citas.
4. `reiniciar` limpia la conversación (no la sesión); `salir` cierra sesión.

Cada paciente solo puede ver y modificar sus propios datos. Las herramientas del
modelo reciben el paciente desde la sesión, nunca desde el texto del chat.

### Recepcionista

La cuenta se crea automáticamente la primera vez que se inicializa la base:

| Campo      | Valor               |
|------------|---------------------|
| DNI        | `70000001`          |
| Contraseña | `recepcion123`      |
| Nombre     | `Recepción Central` |

Al iniciar sesión, el sistema detecta el rol y abre el menú administrativo (no
usa el chat):

1. Listar pacientes.
2. Listar doctores con especialidad y horario.
3. Listar citas con filtros opcionales por fecha, estado, doctor o DNI.
4. Cancelar una cita confirmada de cualquier paciente, buscándola con los
   mismos filtros del listado (fecha, estado, doctor y DNI).
5. Registrar un doctor con nombre, especialidad y horario.
6. Actualizar parcialmente un doctor (vacío conserva el valor actual).
7. Cerrar sesión.

La recepcionista no puede registrarse desde el menú de pacientes; su cuenta es
precargada. El registro de pacientes rechaza el DNI y el email de recepción.

## Estructura del proyecto

```text
app.py                              # punto de entrada: login y enrutado por rol
consultorio/
  datos/
    conexion.py                     # conexión SQLite y DB_PATH
    esquema.py                      # creación, migración y seed
  seguridad/
    passwords.py                    # PBKDF2-SHA256
  autenticacion/
    servicio.py                     # login unificado y registro de pacientes
  dominio/
    citas.py                        # reglas de citas del paciente
    recepcion.py                    # servicios administrativos
  agente/
    cliente.py                      # cliente Foundry y bucle de herramientas
    prompts.py                      # instrucciones de Alicia
    tools.py                        # tools cerradas sobre paciente_id
  interfaz/
    login.py                        # menú de sesión
    chat.py                         # chat del paciente
    admin.py                        # menú de la recepcionista
    consola.py                      # utilidades de consola
  herramientas/
    ver_registros.py                # volcado de depuración
tests/                              # suite con SQLite temporal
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

## Pruebas

```bash
python -m unittest discover -s tests -v
```

Las pruebas usan una base SQLite temporal y no llaman a Foundry. Cubren reglas
de citas, autenticación, servicios de recepción y el menú administrativo.

## Notas

- La migración de bases anteriores es automática: añade columnas de login y de
  estado, y marca las citas existentes como `confirmado`.
- Si una base antigua tiene citas duplicadas en fecha y hora, el índice único no
  se puede crear y se muestra una advertencia.
- Un paciente creado antes del login (sin contraseña) puede activar su cuenta
  registrándose con su DNI. Es una decisión de demo.
- `ver_registros.py` muestra todos los datos, incluidas recepcionistas: úsalo
  solo en local.
