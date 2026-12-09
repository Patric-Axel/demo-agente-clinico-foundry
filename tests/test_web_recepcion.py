import unittest
from datetime import date, timedelta

from base_web import (
    DNI_RECEPCIONISTA,
    PASSWORD_PACIENTE,
    PASSWORD_RECEPCIONISTA,
    BaseWebTest,
)

from consultorio.dominio.citas import confirmar_cita, reservar_cita


class RecepcionWebTest(BaseWebTest):
    def setUp(self):
        super().setUp()
        self.manana = (date.today() + timedelta(days=1)).isoformat()
        self.iniciar_sesion(
            DNI_RECEPCIONISTA, PASSWORD_RECEPCIONISTA
        )

    def _crear_paciente(self):
        return self.crear_paciente()

    def _reservar(self, paciente_id, doctor_id=1, hora="10:00"):
        resultado = reservar_cita(
            paciente_id, doctor_id, self.manana, hora
        )
        self.assertTrue(resultado["success"], resultado)
        return resultado

    def _confirmar(self, paciente_id, cita_id):
        resultado = confirmar_cita(paciente_id, cita_id)
        self.assertTrue(resultado["success"], resultado)
        return resultado

    def _cita_confirmada(self, paciente_id, doctor_id=1, hora="10:00"):
        reserva = self._reservar(paciente_id, doctor_id, hora)
        self._confirmar(paciente_id, reserva["cita_id"])
        return reserva

    def _cancelar(self, cita_id, filtros=None):
        return self.client.post(
            f"/api/recepcion/citas/{cita_id}/cancelar",
            json={"filtros": filtros or {}},
            headers=self.cabeceras(),
        )

    # ---------- Listados ----------

    def test_lista_pacientes(self):
        self._crear_paciente()
        respuesta = self.client.get("/api/recepcion/pacientes")
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertEqual(datos["total"], 1)
        self.assertEqual(datos["pacientes"][0]["dni"], "11111111")

    def test_lista_doctores_sembrados(self):
        respuesta = self.client.get("/api/recepcion/doctores")
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertEqual(datos["total"], 10)
        self.assertEqual(datos["doctores"][0]["nombre"], "Ana Torres")
        self.assertEqual(datos["doctores"][0]["foto"], "ana-torres.jpg")

    def test_filtra_citas_por_estado(self):
        paciente = self._crear_paciente()
        confirmada = self._cita_confirmada(paciente["id"])
        self._reservar(paciente["id"], doctor_id=2, hora="11:00")

        respuesta = self.client.get(
            "/api/recepcion/citas?estado=confirmado"
        )
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertEqual(datos["total"], 1)
        self.assertEqual(
            datos["citas"][0]["cita_id"], confirmada["cita_id"]
        )

    def test_filtra_citas_por_dni(self):
        paciente = self._crear_paciente()
        self._cita_confirmada(paciente["id"])

        respuesta = self.client.get(
            "/api/recepcion/citas?dni=11111111"
        )
        datos = respuesta.get_json()
        self.assertEqual(datos["total"], 1)

    def test_filtro_invalido_devuelve_error(self):
        respuesta = self.client.get(
            "/api/recepcion/citas?estado=inventado"
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(respuesta.get_json()["success"])

    # ---------- Cancelación ----------

    def test_cancela_cita_confirmada_dentro_de_los_filtros(self):
        paciente = self._crear_paciente()
        cita = self._cita_confirmada(paciente["id"])

        respuesta = self._cancelar(
            cita["cita_id"], {"estado": "confirmado"}
        )

        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertTrue(datos["success"])
        self.assertEqual(datos["estado"], "cancelado")
        self.assertIn("cancelada", datos["mensaje"].lower())

        listado = self.client.get(
            "/api/recepcion/citas?estado=cancelado"
        ).get_json()
        self.assertEqual(listado["total"], 1)

    def test_rechaza_cancelar_cita_fuera_de_los_filtros(self):
        paciente = self._crear_paciente()
        confirmada = self._cita_confirmada(paciente["id"])
        self._reservar(paciente["id"], doctor_id=2, hora="11:00")

        respuesta = self._cancelar(
            confirmada["cita_id"], {"estado": "reservado"}
        )

        self.assertEqual(respuesta.status_code, 409)
        self.assertFalse(respuesta.get_json()["success"])
        self.assertIn(
            "no está entre los resultados",
            respuesta.get_json()["mensaje"],
        )

        siguen = self.client.get(
            "/api/recepcion/citas?estado=confirmado"
        ).get_json()
        self.assertEqual(siguen["total"], 1)

    def test_no_cancela_una_reserva_temporal(self):
        paciente = self._crear_paciente()
        reserva = self._reservar(paciente["id"])

        respuesta = self._cancelar(
            reserva["cita_id"], {"estado": "reservado"}
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(respuesta.get_json()["success"])
        self.assertIn("confirmadas", respuesta.get_json()["mensaje"])

    # ---------- Doctores ----------

    def test_registra_doctor(self):
        respuesta = self.client.post(
            "/api/recepcion/doctores",
            json={
                "nombre": "Elena Ruiz",
                "especialidad": "Psicología Educativa",
                "hora_inicio": "09:00",
                "hora_fin": "17:00",
            },
            headers=self.cabeceras(),
        )

        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.get_json()
        self.assertTrue(datos["success"])
        self.assertEqual(datos["doctor"]["nombre"], "Elena Ruiz")

        listado = self.client.get(
            "/api/recepcion/doctores"
        ).get_json()
        self.assertEqual(listado["total"], 11)

    def test_actualiza_doctor_parcialmente(self):
        respuesta = self.client.put(
            "/api/recepcion/doctores/1",
            json={"especialidad": "Terapia Sistémica"},
            headers=self.cabeceras(),
        )

        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertTrue(datos["success"])
        self.assertEqual(
            datos["doctor"]["especialidad"], "Terapia Sistémica"
        )
        self.assertEqual(datos["doctor"]["nombre"], "Ana Torres")
        self.assertEqual(datos["doctor"]["hora_inicio"], "09:00")

    def test_rechaza_horario_invalido(self):
        respuesta = self.client.post(
            "/api/recepcion/doctores",
            json={
                "nombre": "Doctor Tarde",
                "especialidad": "Psicología Clínica",
                "hora_inicio": "09:00",
                "hora_fin": "19:00",
            },
            headers=self.cabeceras(),
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(respuesta.get_json()["success"])
        self.assertIn("18:00", respuesta.get_json()["mensaje"])

    def test_actualizar_doctor_avisa_conflicto_de_horario(self):
        paciente = self._crear_paciente()
        self._cita_confirmada(paciente["id"], doctor_id=1, hora="16:00")

        respuesta = self.client.put(
            "/api/recepcion/doctores/1",
            json={"hora_inicio": "09:00", "hora_fin": "16:00"},
            headers=self.cabeceras(),
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn(
            "fuera del nuevo horario",
            respuesta.get_json()["mensaje"],
        )

    # ---------- Permisos ----------

    def test_paciente_no_accede_a_las_apis_de_recepcion(self):
        self.cerrar_sesion()
        self.crear_paciente()
        self.iniciar_sesion("11111111", PASSWORD_PACIENTE)

        respuesta = self.client.get("/api/recepcion/pacientes")
        self.assertEqual(respuesta.status_code, 403)
        self.assertFalse(respuesta.get_json()["success"])

    def test_api_de_recepcion_exige_csrf(self):
        respuesta = self.client.post(
            "/api/recepcion/doctores",
            json={
                "nombre": "Sin Token",
                "especialidad": "Psicología Clínica",
                "hora_inicio": "09:00",
                "hora_fin": "17:00",
            },
        )
        self.assertEqual(respuesta.status_code, 400)


if __name__ == "__main__":
    unittest.main()
