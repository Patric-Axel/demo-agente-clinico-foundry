import unittest
from datetime import date, datetime, timedelta

from base_recepcion import BaseRecepcionTest

from consultorio.datos.conexion import obtener_conexion
from consultorio.dominio.citas import confirmar_cita, reservar_cita
from consultorio.dominio.recepcion import listar_citas


class ListarCitasTest(BaseRecepcionTest):
    def setUp(self):
        super().setUp()
        self.manana = (date.today() + timedelta(days=1)).isoformat()
        self.pasado_manana = (date.today() + timedelta(days=2)).isoformat()

        self.paciente = self._crear_paciente(
            dni="11111111",
            nombre="Ana Pérez",
            telefono="111111111",
            email="ana@example.com",
        )
        self.otro_paciente = self._crear_paciente(
            dni="22222222",
            nombre="Beto Gómez",
            telefono="222222222",
            email="beto@example.com",
        )

    def _reservar(
        self,
        paciente_id=None,
        doctor_id=1,
        hora="10:00",
        fecha=None,
    ):
        resultado = reservar_cita(
            paciente_id or self.paciente["id"],
            doctor_id,
            fecha or self.manana,
            hora,
        )
        self.assertTrue(resultado["success"], resultado)
        return resultado

    def _confirmar(self, cita_id, paciente_id=None):
        resultado = confirmar_cita(
            paciente_id or self.paciente["id"], cita_id
        )
        self.assertTrue(resultado["success"], resultado)
        return resultado

    def test_lista_todas_las_citas_con_datos_de_paciente_y_doctor(self):
        confirmada = self._reservar(doctor_id=1, hora="10:00")
        self._confirmar(confirmada["cita_id"])
        reservada = self._reservar(
            paciente_id=self.otro_paciente["id"],
            doctor_id=2,
            hora="11:00",
        )

        resultado = listar_citas()

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["total"], 2)
        self.assertEqual(
            [cita["cita_id"] for cita in resultado["citas"]],
            [confirmada["cita_id"], reservada["cita_id"]],
        )

        primera = resultado["citas"][0]
        self.assertEqual(primera["paciente"], "Ana Pérez")
        self.assertEqual(primera["dni"], "11111111")
        self.assertEqual(primera["doctor"], "Ana Torres")
        self.assertEqual(primera["especialidad"], "Psicología Clínica")
        self.assertEqual(primera["fecha"], self.manana)
        self.assertEqual(primera["hora"], "10:00")
        self.assertEqual(primera["estado"], "confirmado")

        segunda = resultado["citas"][1]
        self.assertEqual(segunda["paciente"], "Beto Gómez")
        self.assertEqual(segunda["doctor"], "Luis Mendoza")
        self.assertEqual(segunda["estado"], "reservado")

    def test_filtra_por_fecha(self):
        self._reservar(hora="10:00")
        self._reservar(
            paciente_id=self.otro_paciente["id"],
            doctor_id=2,
            hora="11:00",
            fecha=self.pasado_manana,
        )

        resultado = listar_citas(fecha=self.manana)

        self.assertEqual(resultado["total"], 1)
        self.assertEqual(resultado["citas"][0]["fecha"], self.manana)

    def test_filtra_por_estado(self):
        confirmada = self._reservar(hora="10:00")
        self._confirmar(confirmada["cita_id"])
        self._reservar(
            paciente_id=self.otro_paciente["id"],
            doctor_id=2,
            hora="11:00",
        )

        resultado = listar_citas(estado="confirmado")

        self.assertEqual(resultado["total"], 1)
        self.assertEqual(
            resultado["citas"][0]["cita_id"], confirmada["cita_id"]
        )
        self.assertEqual(resultado["citas"][0]["estado"], "confirmado")

    def test_filtra_por_doctor(self):
        self._reservar(doctor_id=1, hora="10:00")
        self._reservar(
            paciente_id=self.otro_paciente["id"],
            doctor_id=2,
            hora="11:00",
        )

        resultado = listar_citas(doctor_id=2)

        self.assertEqual(resultado["total"], 1)
        self.assertEqual(resultado["citas"][0]["doctor_id"], 2)
        self.assertEqual(resultado["citas"][0]["doctor"], "Luis Mendoza")

    def test_filtra_por_dni(self):
        self._reservar(hora="10:00")
        self._reservar(
            paciente_id=self.otro_paciente["id"],
            doctor_id=2,
            hora="11:00",
        )

        resultado = listar_citas(dni="22222222")

        self.assertEqual(resultado["total"], 1)
        self.assertEqual(resultado["citas"][0]["dni"], "22222222")

    def test_filtros_combinados(self):
        self._reservar(doctor_id=1, hora="10:00")
        self._reservar(
            paciente_id=self.otro_paciente["id"],
            doctor_id=2,
            hora="11:00",
        )

        resultado = listar_citas(fecha=self.manana, dni="11111111")

        self.assertEqual(resultado["total"], 1)
        self.assertEqual(resultado["citas"][0]["dni"], "11111111")

    def test_sin_resultados_devuelve_lista_vacia(self):
        self._reservar()

        resultado = listar_citas(dni="99999999")

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["total"], 0)
        self.assertEqual(resultado["citas"], [])

    def test_reserva_expirada_se_lista_como_expirada(self):
        reserva = self._reservar()
        pasado = (datetime.now() - timedelta(minutes=1)).isoformat(
            timespec="seconds"
        )
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE citas SET reserva_expira_en = ? WHERE id = ?",
                (pasado, reserva["cita_id"]),
            )

        resultado = listar_citas(estado="expirado")

        self.assertEqual(resultado["total"], 1)
        self.assertEqual(
            resultado["citas"][0]["cita_id"], reserva["cita_id"]
        )

    def test_rechaza_filtros_invalidos(self):
        casos = (
            ({"fecha": "2026/01/01"}, "YYYY-MM-DD"),
            ({"estado": "pendiente"}, "estado"),
            ({"doctor_id": "abc"}, "doctor_id"),
            ({"dni": "123"}, "DNI"),
        )

        for filtros, texto in casos:
            with self.subTest(filtros=filtros):
                resultado = listar_citas(**filtros)
                self.assertFalse(resultado["success"], resultado)
                self.assertIn(texto, resultado["mensaje"])

    def test_no_expone_datos_de_login_del_paciente(self):
        self._reservar()

        cita = listar_citas()["citas"][0]

        self.assertNotIn("password_hash", cita)
        self.assertNotIn("password_salt", cita)


if __name__ == "__main__":
    unittest.main()
