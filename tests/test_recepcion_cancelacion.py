import unittest
from datetime import date, datetime, timedelta

from base_recepcion import BaseRecepcionTest

from consultorio.datos.conexion import obtener_conexion
from consultorio.dominio.citas import confirmar_cita, reservar_cita
from consultorio.dominio.recepcion import (
    cancelar_cita_recepcionista,
    listar_citas,
)


class CancelarCitaRecepcionTest(BaseRecepcionTest):
    def setUp(self):
        super().setUp()
        self.manana = (date.today() + timedelta(days=1)).isoformat()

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

    def _reservar(self, paciente_id=None, doctor_id=1, hora="10:00"):
        resultado = reservar_cita(
            paciente_id or self.paciente["id"],
            doctor_id,
            self.manana,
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

    def _confirmar_cita(self, paciente_id=None, doctor_id=1, hora="10:00"):
        reserva = self._reservar(paciente_id, doctor_id, hora)
        self._confirmar(reserva["cita_id"], paciente_id)
        return reserva

    def test_cancela_cita_confirmada_de_cualquier_paciente(self):
        reserva = self._confirmar_cita(
            paciente_id=self.otro_paciente["id"],
            doctor_id=2,
            hora="11:00",
        )

        resultado = cancelar_cita_recepcionista(reserva["cita_id"])

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["cita_id"], reserva["cita_id"])
        self.assertEqual(resultado["estado"], "cancelado")
        self.assertEqual(resultado["paciente"], "Beto Gómez")
        self.assertEqual(resultado["dni"], "22222222")
        self.assertEqual(resultado["doctor"], "Luis Mendoza")
        self.assertEqual(resultado["fecha"], self.manana)
        self.assertEqual(resultado["hora"], "11:00")

        canceladas = listar_citas(estado="cancelado")
        self.assertEqual(canceladas["total"], 1)
        self.assertEqual(
            canceladas["citas"][0]["cita_id"], reserva["cita_id"]
        )

    def test_no_cancela_una_reserva_temporal(self):
        reserva = self._reservar()

        resultado = cancelar_cita_recepcionista(reserva["cita_id"])

        self.assertFalse(resultado["success"])
        self.assertEqual(
            resultado["mensaje"], "Solo se pueden cancelar citas confirmadas."
        )

        with obtener_conexion() as conexion:
            estado = conexion.execute(
                "SELECT estado FROM citas WHERE id = ?",
                (reserva["cita_id"],),
            ).fetchone()["estado"]

        self.assertEqual(estado, "reservado")

    def test_no_cancela_una_reserva_expirada(self):
        reserva = self._reservar()
        pasado = (datetime.now() - timedelta(minutes=1)).isoformat(
            timespec="seconds"
        )
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE citas SET reserva_expira_en = ? WHERE id = ?",
                (pasado, reserva["cita_id"]),
            )

        resultado = cancelar_cita_recepcionista(reserva["cita_id"])

        self.assertFalse(resultado["success"])
        self.assertIn("confirmadas", resultado["mensaje"])

    def test_no_cancela_una_cita_ya_cancelada(self):
        reserva = self._confirmar_cita()

        self.assertTrue(
            cancelar_cita_recepcionista(reserva["cita_id"])["success"]
        )
        resultado = cancelar_cita_recepcionista(reserva["cita_id"])

        self.assertFalse(resultado["success"])
        self.assertEqual(resultado["mensaje"], "La cita ya está cancelada.")

    def test_cita_inexistente(self):
        resultado = cancelar_cita_recepcionista(999999)

        self.assertFalse(resultado["success"])
        self.assertEqual(
            resultado["mensaje"], "No existe una cita con ese ID."
        )

    def test_cita_id_invalido(self):
        resultado = cancelar_cita_recepcionista("abc")

        self.assertFalse(resultado["success"])
        self.assertIn("cita_id", resultado["mensaje"])

    def test_cancelar_libera_el_horario(self):
        reserva = self._confirmar_cita(hora="10:00")

        self.assertTrue(
            cancelar_cita_recepcionista(reserva["cita_id"])["success"]
        )

        nueva = reservar_cita(
            self.otro_paciente["id"], 2, self.manana, "10:00"
        )
        self.assertTrue(nueva["success"], nueva)


if __name__ == "__main__":
    unittest.main()
