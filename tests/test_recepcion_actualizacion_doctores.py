import unittest
from datetime import date, datetime, timedelta

from base_recepcion import BaseRecepcionTest

from consultorio.datos.conexion import obtener_conexion
from consultorio.dominio.citas import (
    cancelar_cita,
    confirmar_cita,
    listar_doctores,
    reservar_cita,
)
from consultorio.dominio.recepcion import actualizar_doctor


class ActualizarDoctorTest(BaseRecepcionTest):
    def setUp(self):
        super().setUp()
        self.manana = (date.today() + timedelta(days=1)).isoformat()
        self.fecha_cancelable = (date.today() + timedelta(days=2)).isoformat()

        self.paciente = self._crear_paciente(
            dni="11111111",
            nombre="Ana Pérez",
            telefono="111111111",
            email="ana@example.com",
        )

    def _doctor(self, doctor_id=1):
        doctores = listar_doctores()["doctores"]
        return next(
            doctor for doctor in doctores if doctor["id"] == doctor_id
        )

    def _reservar(self, doctor_id=1, hora="10:00", fecha=None):
        resultado = reservar_cita(
            self.paciente["id"], doctor_id, fecha or self.manana, hora
        )
        self.assertTrue(resultado["success"], resultado)
        return resultado

    def _confirmar(self, cita_id):
        resultado = confirmar_cita(self.paciente["id"], cita_id)
        self.assertTrue(resultado["success"], resultado)
        return resultado

    def _cita_confirmada(self, doctor_id=1, hora="10:00", fecha=None):
        reserva = self._reservar(doctor_id, hora, fecha)
        self._confirmar(reserva["cita_id"])
        return reserva

    def test_actualiza_todos_los_campos(self):
        resultado = actualizar_doctor(
            1,
            nombre="Ana Torres Actualizada",
            especialidad="Terapia Cognitiva",
            hora_inicio="10:00",
            hora_fin="18:00",
        )

        self.assertTrue(resultado["success"], resultado)
        doctor = resultado["doctor"]
        self.assertEqual(doctor["id"], 1)
        self.assertEqual(doctor["nombre"], "Ana Torres Actualizada")
        self.assertEqual(doctor["especialidad"], "Terapia Cognitiva")
        self.assertEqual(doctor["hora_inicio"], "10:00")
        self.assertEqual(doctor["hora_fin"], "18:00")

        guardado = self._doctor(1)
        self.assertEqual(guardado["nombre"], "Ana Torres Actualizada")
        self.assertEqual(guardado["hora_inicio"], "10:00")

    def test_actualiza_solo_nombre_y_conserva_el_resto(self):
        resultado = actualizar_doctor(1, nombre="Ana Nueva")

        self.assertTrue(resultado["success"], resultado)
        doctor = resultado["doctor"]
        self.assertEqual(doctor["nombre"], "Ana Nueva")
        self.assertEqual(doctor["especialidad"], "Psicología Clínica")
        self.assertEqual(doctor["hora_inicio"], "09:00")
        self.assertEqual(doctor["hora_fin"], "17:00")

    def test_actualiza_solo_hora_de_inicio(self):
        resultado = actualizar_doctor(1, hora_inicio="10:00")

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["doctor"]["hora_inicio"], "10:00")
        self.assertEqual(resultado["doctor"]["hora_fin"], "17:00")

    def test_actualiza_solo_hora_de_fin(self):
        resultado = actualizar_doctor(1, hora_fin="16:00")

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["doctor"]["hora_inicio"], "09:00")
        self.assertEqual(resultado["doctor"]["hora_fin"], "16:00")

    def test_rechaza_doctor_inexistente(self):
        resultado = actualizar_doctor(999999, nombre="Nadie")

        self.assertFalse(resultado["success"])
        self.assertEqual(resultado["mensaje"], "Doctor no encontrado.")

    def test_rechaza_doctor_id_invalido(self):
        resultado = actualizar_doctor("abc", nombre="Nadie")

        self.assertFalse(resultado["success"])
        self.assertIn("doctor_id", resultado["mensaje"])

    def test_rechaza_si_no_se_indica_ningun_campo(self):
        resultado = actualizar_doctor(1)

        self.assertFalse(resultado["success"])
        self.assertIn("al menos un campo", resultado["mensaje"])

    def test_rechaza_nombre_o_especialidad_invalidos(self):
        casos = (
            ({"nombre": ""}, "nombre"),
            ({"nombre": "AB"}, "nombre"),
            ({"especialidad": ""}, "especialidad"),
            ({"especialidad": "AB"}, "especialidad"),
        )

        for campos, texto in casos:
            with self.subTest(campos=campos):
                resultado = actualizar_doctor(1, **campos)
                self.assertFalse(resultado["success"])
                self.assertIn(texto, resultado["mensaje"].lower())

    def test_rechaza_horario_invalido_y_no_guarda_cambios(self):
        casos = (
            {"hora_inicio": "18:00"},
            {"hora_inicio": "07:00"},
            {"hora_fin": "17:30"},
            {"hora_inicio": "15:00", "hora_fin": "10:00"},
            {"hora_inicio": "10:00", "hora_fin": "10:00"},
        )

        for campos in casos:
            with self.subTest(campos=campos):
                resultado = actualizar_doctor(1, **campos)
                self.assertFalse(resultado["success"], resultado)

        doctor = self._doctor(1)
        self.assertEqual(doctor["hora_inicio"], "09:00")
        self.assertEqual(doctor["hora_fin"], "17:00")

    def test_rechaza_cambio_que_deja_una_cita_confirmada_fuera(self):
        self._cita_confirmada(doctor_id=1, hora="10:00")

        resultado = actualizar_doctor(
            1, hora_inicio="11:00", hora_fin="17:00"
        )

        self.assertFalse(resultado["success"])
        self.assertIn("fuera del nuevo horario", resultado["mensaje"])

        doctor = self._doctor(1)
        self.assertEqual(doctor["hora_inicio"], "09:00")
        self.assertEqual(doctor["hora_fin"], "17:00")

    def test_rechaza_cambio_que_deja_una_reserva_temporal_fuera(self):
        self._reservar(doctor_id=1, hora="10:00")

        resultado = actualizar_doctor(
            1, hora_inicio="11:00", hora_fin="17:00"
        )

        self.assertFalse(resultado["success"])
        self.assertIn("fuera del nuevo horario", resultado["mensaje"])

    def test_permite_cambio_si_las_citas_siguen_dentro(self):
        self._cita_confirmada(doctor_id=1, hora="10:00")

        resultado = actualizar_doctor(
            1, hora_inicio="08:00", hora_fin="18:00"
        )

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["doctor"]["hora_inicio"], "08:00")
        self.assertEqual(resultado["doctor"]["hora_fin"], "18:00")

    def test_cita_cancelada_no_bloquea_el_cambio(self):
        reserva = self._cita_confirmada(
            doctor_id=1, hora="10:00", fecha=self.fecha_cancelable
        )
        self.assertTrue(
            cancelar_cita(self.paciente["id"], reserva["cita_id"])["success"]
        )

        resultado = actualizar_doctor(1, hora_inicio="11:00")

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["doctor"]["hora_inicio"], "11:00")

    def test_reserva_expirada_no_bloquea_el_cambio(self):
        reserva = self._reservar(doctor_id=1, hora="10:00")
        pasado = (datetime.now() - timedelta(minutes=1)).isoformat(
            timespec="seconds"
        )
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE citas SET reserva_expira_en = ? WHERE id = ?",
                (pasado, reserva["cita_id"]),
            )

        resultado = actualizar_doctor(1, hora_inicio="11:00")

        self.assertTrue(resultado["success"], resultado)

    def test_cita_pasada_no_bloquea_el_cambio(self):
        ayer = (date.today() - timedelta(days=1)).isoformat()
        with obtener_conexion() as conexion:
            conexion.execute("""
                INSERT INTO citas
                    (paciente_id, doctor_id, fecha, hora, estado, creado_en)
                VALUES (?, ?, ?, ?, 'confirmado', ?)
            """, (
                self.paciente["id"],
                1,
                ayer,
                "10:00",
                datetime.now().isoformat(timespec="seconds"),
            ))

        resultado = actualizar_doctor(1, hora_inicio="11:00")

        self.assertTrue(resultado["success"], resultado)


if __name__ == "__main__":
    unittest.main()
