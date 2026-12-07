import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from base_entorno import forzar_modo_demo

from consultorio.autenticacion.recuperacion import (
    MENSAJE_GENERICO,
    restablecer_password,
    solicitar_recuperacion,
    validar_token,
)
from consultorio.autenticacion.servicio import autenticar, registrar_usuario
from consultorio.datos import conexion
from consultorio.datos.conexion import obtener_conexion
from consultorio.datos.esquema import inicializar_base_datos

DNI_PACIENTE = "11111111"
EMAIL_PACIENTE = "ana@example.com"
PASSWORD_PACIENTE = "secreto123"
DNI_RECEPCIONISTA = "70000001"
EMAIL_RECEPCIONISTA = "recepcion@consultorio.pe"


class EsquemaRecuperacionTest(unittest.TestCase):
    """Verifica la tabla de recuperación de contraseñas."""

    def setUp(self):
        self._directorio = tempfile.TemporaryDirectory()
        conexion.DB_PATH = Path(self._directorio.name) / "prueba.db"
        forzar_modo_demo()
        inicializar_base_datos()

    def tearDown(self):
        self._directorio.cleanup()

    def test_crea_tabla_e_indice_de_recuperacion(self):
        with obtener_conexion() as base:
            columnas = {
                fila["name"]
                for fila in base.execute(
                    "PRAGMA table_info(recuperaciones_password)"
                )
            }
            indice = base.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'index' AND name = 'idx_recuperaciones_usuario'"
            ).fetchone()

        self.assertEqual(
            columnas,
            {
                "id",
                "rol",
                "usuario_id",
                "email",
                "token_hash",
                "creado_en",
                "expira_en",
                "usado_en",
            },
        )
        self.assertIsNotNone(indice)

    def test_inicializacion_es_idempotente(self):
        inicializar_base_datos()

        with obtener_conexion() as base:
            total = base.execute(
                "SELECT COUNT(*) FROM sqlite_master "
                "WHERE type = 'table' AND name = 'recuperaciones_password'"
            ).fetchone()[0]

        self.assertEqual(total, 1)


class RecuperacionServicioTest(unittest.TestCase):
    """Pruebas del servicio de recuperación con SQLite temporal."""

    def setUp(self):
        self._directorio = tempfile.TemporaryDirectory()
        conexion.DB_PATH = Path(self._directorio.name) / "prueba.db"
        forzar_modo_demo()
        inicializar_base_datos()

        self.enviados = []
        resultado = registrar_usuario(
            DNI_PACIENTE,
            "Ana Pérez",
            "111111111",
            EMAIL_PACIENTE,
            PASSWORD_PACIENTE,
        )
        self.assertTrue(resultado["success"], resultado)
        self.paciente = resultado["usuario"]

    def tearDown(self):
        self._directorio.cleanup()

    # ---------- Utilidades ----------

    def _capturar(self, destinatario, asunto, texto):
        self.enviados.append({
            "destinatario": destinatario,
            "asunto": asunto,
            "texto": texto,
        })
        return True

    def _solicitar(self, dni=DNI_PACIENTE, email=EMAIL_PACIENTE, mostrar="1"):
        with patch.dict(
            os.environ,
            {
                "RECUPERACION_MOSTRAR_ENLACE": mostrar,
                "RECUPERACION_TTL_MINUTOS": "30",
            },
        ):
            return solicitar_recuperacion(
                dni,
                email,
                "https://demo.example",
                enviar=self._capturar,
            )

    def _token(self):
        texto = self.enviados[-1]["texto"]
        return texto.split("/recuperar/")[-1].split()[0]

    def _crear_paciente(self, dni, email, nombre="Otro Paciente"):
        resultado = registrar_usuario(
            dni, nombre, "222222222", email, PASSWORD_PACIENTE
        )
        self.assertTrue(resultado["success"], resultado)
        return resultado["usuario"]

    # ---------- Solicitud ----------

    def test_solicitud_valida_envia_correo_y_devuelve_enlace_demo(self):
        resultado = self._solicitar()

        self.assertTrue(resultado["success"])
        self.assertEqual(resultado["mensaje"], MENSAJE_GENERICO)
        self.assertIn("/recuperar/", resultado["enlace_demo"])
        self.assertEqual(len(self.enviados), 1)
        self.assertEqual(
            self.enviados[0]["destinatario"], EMAIL_PACIENTE
        )
        self.assertIn("Alicia", self.enviados[0]["asunto"])

    def test_cuenta_inexistente_responde_igual_sin_enviar(self):
        resultado = self._solicitar(dni="99999999")

        self.assertTrue(resultado["success"])
        self.assertEqual(resultado["mensaje"], MENSAJE_GENERICO)
        self.assertIsNone(resultado["enlace_demo"])
        self.assertEqual(self.enviados, [])

    def test_email_incorrecto_no_envia(self):
        resultado = self._solicitar(email="otra@example.com")

        self.assertTrue(resultado["success"])
        self.assertIsNone(resultado["enlace_demo"])
        self.assertEqual(self.enviados, [])

    def test_cuenta_sin_password_no_genera_token(self):
        with obtener_conexion() as base:
            base.execute(
                "INSERT INTO pacientes (dni, nombre, telefono, email) "
                "VALUES (?, ?, ?, ?)",
                (
                    "22222222",
                    "Demo Sin Clave",
                    "222222222",
                    "demo@example.com",
                ),
            )

        resultado = self._solicitar(
            dni="22222222", email="demo@example.com"
        )

        self.assertIsNone(resultado["enlace_demo"])
        self.assertEqual(self.enviados, [])

    def test_recepcionista_puede_recuperar(self):
        resultado = self._solicitar(
            dni=DNI_RECEPCIONISTA, email=EMAIL_RECEPCIONISTA
        )

        self.assertIn("/recuperar/", resultado["enlace_demo"])
        self.assertEqual(
            self.enviados[0]["destinatario"], EMAIL_RECEPCIONISTA
        )
        self.assertTrue(validar_token(self._token())["valido"])

    def test_email_es_case_insensitive(self):
        resultado = self._solicitar(email="ANA@EXAMPLE.COM")

        self.assertIn("/recuperar/", resultado["enlace_demo"])
        self.assertEqual(len(self.enviados), 1)

    def test_enlace_demo_se_oculta_si_se_desactiva(self):
        resultado = self._solicitar(mostrar="0")

        self.assertIsNone(resultado["enlace_demo"])
        self.assertEqual(len(self.enviados), 1)

    def test_ttl_configurable_aparece_en_el_mensaje(self):
        with patch.dict(
            os.environ,
            {
                "RECUPERACION_MOSTRAR_ENLACE": "1",
                "RECUPERACION_TTL_MINUTOS": "5",
            },
        ):
            solicitar_recuperacion(
                DNI_PACIENTE,
                EMAIL_PACIENTE,
                "https://demo.example",
                enviar=self._capturar,
            )

        self.assertIn("5 minutos", self.enviados[-1]["texto"])

    def test_limite_de_solicitudes(self):
        for _ in range(3):
            self._solicitar()
        cuarto = self._solicitar()

        self.assertEqual(len(self.enviados), 3)
        self.assertIsNone(cuarto["enlace_demo"])
        self.assertEqual(cuarto["mensaje"], MENSAJE_GENERICO)
        self.assertTrue(validar_token(self._token())["valido"])

    # ---------- Token ----------

    def test_token_valido_y_de_un_solo_uso(self):
        self._solicitar()
        token = self._token()

        validacion = validar_token(token)
        self.assertTrue(validacion["valido"])
        self.assertEqual(validacion["rol"], "paciente")
        self.assertEqual(validacion["nombre"], "Ana Pérez")

        resultado = restablecer_password(token, "nueva-clave-123")
        self.assertTrue(resultado["success"])
        self.assertFalse(validar_token(token)["valido"])
        self.assertFalse(
            restablecer_password(token, "otra-clave-123")["success"]
        )

    def test_login_con_nueva_password(self):
        self._solicitar()
        token = self._token()

        self.assertTrue(
            restablecer_password(token, "nueva-clave-123")["success"]
        )
        self.assertTrue(
            autenticar(DNI_PACIENTE, "nueva-clave-123")["success"]
        )
        self.assertFalse(
            autenticar(DNI_PACIENTE, PASSWORD_PACIENTE)["success"]
        )

    def test_token_expirado_no_sirve(self):
        self._solicitar()
        token = self._token()

        with obtener_conexion() as base:
            base.execute(
                "UPDATE recuperaciones_password SET expira_en = ?",
                ("2000-01-01T00:00:00",),
            )

        self.assertFalse(validar_token(token)["valido"])
        self.assertFalse(
            restablecer_password(token, "nueva-clave-123")["success"]
        )

    def test_password_corta_no_consume_el_token(self):
        self._solicitar()
        token = self._token()

        resultado = restablecer_password(token, "corta")

        self.assertFalse(resultado["success"])
        self.assertIn("al menos 8", resultado["mensaje"])
        self.assertTrue(validar_token(token)["valido"])
        self.assertTrue(
            autenticar(DNI_PACIENTE, PASSWORD_PACIENTE)["success"]
        )

    def test_nueva_solicitud_invalida_el_token_anterior(self):
        self._solicitar()
        primero = self._token()
        self._solicitar()
        segundo = self._token()

        self.assertNotEqual(primero, segundo)
        self.assertFalse(validar_token(primero)["valido"])
        self.assertTrue(validar_token(segundo)["valido"])

    def test_token_de_un_usuario_no_cambia_la_password_de_otro(self):
        self._crear_paciente("22222222", "otro@example.com")
        self._solicitar()
        token_ana = self._token()
        self._solicitar(dni="22222222", email="otro@example.com")
        token_otro = self._token()

        self.assertNotEqual(token_ana, token_otro)
        self.assertTrue(
            restablecer_password(token_ana, "nueva-ana-123")["success"]
        )
        self.assertTrue(
            autenticar("22222222", PASSWORD_PACIENTE)["success"]
        )
        self.assertFalse(
            autenticar("22222222", "nueva-ana-123")["success"]
        )

    def test_token_vacio_o_inexistente_no_sirve(self):
        self.assertFalse(validar_token("")["valido"])
        self.assertFalse(validar_token("no-existe")["valido"])
        self.assertFalse(
            restablecer_password("", "nueva-clave-123")["success"]
        )
        self.assertFalse(
            restablecer_password("no-existe", "nueva-clave-123")["success"]
        )


if __name__ == "__main__":
    unittest.main()
