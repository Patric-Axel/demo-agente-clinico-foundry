# Agente clínico con login y citas

Demo de agente conversacional para un consultorio psicológico sobre Azure AI
Foundry (Responses API + Function Calling). Incluye registro e inicio de sesión
de pacientes, reserva temporal de citas, confirmación, cancelación y consulta
de datos propios.

## Requisitos
- Python 3.10 o superior.
- SDK de OpenAI: `pip install openai`.
- Una cuenta de Azure AI Foundry con un modelo desplegado.

## Configuración

Variables de entorno necesarias:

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

La primera ejecución crea o migra `consultorio.db` y siembra 10 doctores.

Comandos auxiliares:

```bash
python database.py       # crea/migra la base e imprime la ruta
python ver_registros.py  # volcado local de pacientes y citas
```

## Uso

1. Elige `2) Registrarse` y crea la cuenta con DNI, nombre, teléfono, email y
   contraseña (mínimo 8 caracteres).
2. Inicia sesión con **DNI + contraseña**.
3. Conversa con Alicia: pide doctores, consulta horarios, reserva, confirma,
   cancela o revisa tus citas.
4. `reiniciar` limpia la conversación (no la sesión); `salir` cierra sesión.

Cada usuario solo puede ver y modificar sus propios datos. Las herramientas del
modelo reciben el paciente desde la sesión, nunca desde el texto del chat.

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

Las pruebas usan una base SQLite temporal (`DB_PATH`) y no llaman a Foundry.

## Notas

- La migración de bases anteriores es automática: añade columnas de login y de
  estado, y marca las citas existentes como `confirmado`.
- Si una base antigua tiene citas duplicadas en fecha y hora, el índice único no
  se puede crear y se muestra una advertencia.
- Un paciente creado antes del login (sin contraseña) puede activar su cuenta
  registrándose con su DNI. Es una decisión de demo.
- `ver_registros.py` muestra todos los datos: úsalo solo en local.
