import unittest
from datetime import date, timedelta

from base_recepcion import BaseRecepcionTest

from consultorio.dominio.citas import consultar_disponibilidad, listar_doctores
from consultorio.dominio.recepcion import registrar_doctor


class RegistrarDoctorTest(BaseRecepcionTest):
    def setUp(self):
        super().setUp()
        self.manana = (date.today() + timedelta(days=1)).isoformat()

    def test_registra_doctor_valido(self):
        resultado = registrar_doctor(
            "Elena Ruiz", "Psicología Educativa", "09:00", "17:00"
        )

        self.assertTrue(resultado["success"], resultado)
        doctor = resultado["doctor"]
        self.assertIsInstance(doctor["id"], int)
        self.assertEqual(doctor["nombre"], "Elena Ruiz")
        self.assertEqual(doctor["especialidad"], "Psicología Educativa")
        self.assertEqual(doctor["hora_inicio"], "09:00")
        self.assertEqual(doctor["hora_fin"], "17:00")

        listado = listar_doctores()
        self.assertEqual(listado["total"], 11)
        self.assertIn(
            doctor["id"], [item["id"] for item in listado["doctores"]]
        )

    def test_normaliza_espacios_en_nombre_y_especialidad(self):
        resultado = registrar_doctor(
            "  Elena Ruiz  ", "  Psicología Educativa  ", "09:00", "17:00"
        )

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["doctor"]["nombre"], "Elena Ruiz")
        self.assertEqual(
            resultado["doctor"]["especialidad"], "Psicología Educativa"
        )

    def test_rechaza_nombre_corto_o_vacio(self):
        for nombre in ("", "   ", "AB"):
            with self.subTest(nombre=nombre):
                resultado = registrar_doctor(
                    nombre, "Psicología Educativa", "09:00", "17:00"
                )
                self.assertFalse(resultado["success"])
                self.assertIn("nombre", resultado["mensaje"].lower())

    def test_rechaza_especialidad_corta_o_vacia(self):
        for especialidad in ("", "   ", "AB"):
            with self.subTest(especialidad=especialidad):
                resultado = registrar_doctor(
                    "Elena Ruiz", especialidad, "09:00", "17:00"
                )
                self.assertFalse(resultado["success"])
                self.assertIn("especialidad", resultado["mensaje"].lower())

    def test_rechaza_formato_de_hora_invalido(self):
        casos = (
            ("9:00", "17:00"),
            ("09:00", "17"),
            ("abc", "17:00"),
            ("09:00", "17:60"),
        )

        for hora_inicio, hora_fin in casos:
            with self.subTest(inicio=hora_inicio, fin=hora_fin):
                resultado = registrar_doctor(
                    "Elena Ruiz", "Psicología", hora_inicio, hora_fin
                )
                self.assertFalse(resultado["success"])
                self.assertIn("hora", resultado["mensaje"].lower())

    def test_rechaza_horas_fuera_del_horario_del_consultorio(self):
        casos = (
            ("07:00", "15:00"),
            ("08:00", "19:00"),
            ("18:00", "18:00"),
            ("08:30", "16:00"),
            ("09:00", "17:30"),
        )

        for hora_inicio, hora_fin in casos:
            with self.subTest(inicio=hora_inicio, fin=hora_fin):
                resultado = registrar_doctor(
                    "Elena Ruiz", "Psicología", hora_inicio, hora_fin
                )
                self.assertFalse(resultado["success"])
                self.assertIn("hora", resultado["mensaje"].lower())

    def test_rechaza_hora_fin_menor_o_igual_que_inicio(self):
        casos = (
            ("15:00", "10:00"),
            ("10:00", "10:00"),
            ("17:00", "08:00"),
        )

        for hora_inicio, hora_fin in casos:
            with self.subTest(inicio=hora_inicio, fin=hora_fin):
                resultado = registrar_doctor(
                    "Elena Ruiz", "Psicología", hora_inicio, hora_fin
                )
                self.assertFalse(resultado["success"])
                self.assertIn("posterior", resultado["mensaje"].lower())

    def test_permite_terminar_a_las_18(self):
        resultado = registrar_doctor(
            "Elena Ruiz", "Psicología", "17:00", "18:00"
        )

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["doctor"]["hora_fin"], "18:00")

    def test_el_horario_del_nuevo_doctor_se_respeta_en_disponibilidad(self):
        resultado = registrar_doctor(
            "Elena Ruiz", "Psicología", "08:00", "10:00"
        )
        self.assertTrue(resultado["success"], resultado)
        doctor_id = resultado["doctor"]["id"]

        disponibilidad = consultar_disponibilidad(doctor_id, self.manana)

        self.assertTrue(disponibilidad["success"], disponibilidad)
        self.assertIn("08:00", disponibilidad["slots_disponibles"])
        self.assertIn("09:00", disponibilidad["slots_disponibles"])
        self.assertNotIn("10:00", disponibilidad["slots_disponibles"])


if __name__ == "__main__":
    unittest.main()
