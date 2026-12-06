import unittest

from base_recepcion import BaseRecepcionTest

from consultorio.dominio.recepcion import listar_pacientes


class ListarPacientesTest(BaseRecepcionTest):
    def test_lista_vacia(self):
        resultado = listar_pacientes()

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["total"], 0)
        self.assertEqual(resultado["pacientes"], [])

    def test_lista_todos_los_pacientes_ordenados_por_id(self):
        primero = self._crear_paciente(
            dni="11111111",
            nombre="Ana Pérez",
            telefono="111111111",
            email="ana@example.com",
        )
        segundo = self._crear_paciente(
            dni="22222222",
            nombre="Beto Gómez",
            telefono="222222222",
            email="beto@example.com",
        )

        resultado = listar_pacientes()

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["total"], 2)
        self.assertEqual(
            [paciente["id"] for paciente in resultado["pacientes"]],
            [primero["id"], segundo["id"]],
        )
        self.assertEqual(
            [paciente["dni"] for paciente in resultado["pacientes"]],
            ["11111111", "22222222"],
        )

    def test_devuelve_los_datos_de_contacto_esperados(self):
        self._crear_paciente(
            dni="33333333",
            nombre="Carla Díaz",
            telefono="333333333",
            email="carla@example.com",
        )

        paciente = listar_pacientes()["pacientes"][0]

        self.assertEqual(paciente["dni"], "33333333")
        self.assertEqual(paciente["nombre"], "Carla Díaz")
        self.assertEqual(paciente["telefono"], "333333333")
        self.assertEqual(paciente["email"], "carla@example.com")
        self.assertIn("creado_en", paciente)

    def test_no_expone_password_ni_salt(self):
        self._crear_paciente()

        paciente = listar_pacientes()["pacientes"][0]

        self.assertNotIn("password_hash", paciente)
        self.assertNotIn("password_salt", paciente)


if __name__ == "__main__":
    unittest.main()
