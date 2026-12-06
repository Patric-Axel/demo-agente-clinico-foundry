import unittest

from base_recepcion import (
    DNI_RECEPCIONISTA,
    PASSWORD_PACIENTE,
    PASSWORD_RECEPCIONISTA,
    BaseRecepcionTest,
)

from consultorio.autenticacion.servicio import autenticar, registrar_usuario
from consultorio.datos.conexion import obtener_conexion
from consultorio.datos.esquema import inicializar_base_datos


class LoginRecepcionistaTest(BaseRecepcionTest):
    def test_login_recepcionista_precargada(self):
        resultado = autenticar(DNI_RECEPCIONISTA, PASSWORD_RECEPCIONISTA)

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["usuario"]["rol"], "recepcionista")
        self.assertEqual(resultado["usuario"]["dni"], DNI_RECEPCIONISTA)
        self.assertEqual(resultado["usuario"]["nombre"], "Recepción Central")

    def test_login_recepcionista_con_password_incorrecta(self):
        resultado = autenticar(DNI_RECEPCIONISTA, "otra-clave")

        self.assertFalse(resultado["success"])
        self.assertEqual(resultado["mensaje"], "DNI o contraseña incorrectos.")

    def test_login_paciente_devuelve_rol_paciente(self):
        self._crear_paciente()

        resultado = autenticar("11111111", PASSWORD_PACIENTE)

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["usuario"]["rol"], "paciente")

    def test_seed_de_recepcionista_es_idempotente(self):
        inicializar_base_datos()

        with obtener_conexion() as conexion:
            total = conexion.execute(
                "SELECT COUNT(*) FROM recepcionistas"
            ).fetchone()[0]

        self.assertEqual(total, 1)

    def test_password_de_recepcionista_no_se_guarda_en_claro(self):
        with obtener_conexion() as conexion:
            fila = conexion.execute(
                """
                SELECT password_hash, password_salt
                FROM recepcionistas
                WHERE dni = ?
                """,
                (DNI_RECEPCIONISTA,),
            ).fetchone()

        self.assertIsNotNone(fila)
        self.assertTrue(fila["password_hash"])
        self.assertTrue(fila["password_salt"])
        self.assertNotEqual(fila["password_hash"], PASSWORD_RECEPCIONISTA)

    def test_paciente_no_puede_registrarse_con_dni_de_recepcionista(self):
        resultado = registrar_usuario(
            DNI_RECEPCIONISTA,
            "Intruso",
            "999999999",
            "intruso@example.com",
            PASSWORD_PACIENTE,
        )

        self.assertFalse(resultado["success"])
        self.assertIn("recepcionista", resultado["mensaje"].lower())


if __name__ == "__main__":
    unittest.main()
