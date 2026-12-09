import io
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta
from unittest.mock import patch

from base_recepcion import BaseRecepcionTest

from consultorio.dominio.citas import (
    confirmar_cita,
    listar_doctores,
    reservar_cita,
)
from consultorio.dominio.recepcion import listar_citas
from consultorio.interfaz import admin


def _entradas(*valores):
    return patch("builtins.input", side_effect=list(valores))


class MenuRecepcionTest(BaseRecepcionTest):
    def setUp(self):
        super().setUp()
        self.manana = (date.today() + timedelta(days=1)).isoformat()
        self.paciente = self._crear_paciente(
            dni="11111111",
            nombre="Ana Pérez",
            telefono="111111111",
            email="ana@example.com",
        )

    def _reservar(self, doctor_id=1, hora="10:00"):
        resultado = reservar_cita(
            self.paciente["id"], doctor_id, self.manana, hora
        )
        self.assertTrue(resultado["success"], resultado)
        return resultado

    def _confirmar(self, cita_id):
        resultado = confirmar_cita(self.paciente["id"], cita_id)
        self.assertTrue(resultado["success"], resultado)
        return resultado

    def _cita_confirmada(self, doctor_id=1, hora="10:00"):
        reserva = self._reservar(doctor_id, hora)
        self._confirmar(reserva["cita_id"])
        return reserva

    def _capturar(self, funcion, *valores):
        salida = io.StringIO()
        with _entradas(*valores), redirect_stdout(salida):
            resultado = funcion()
        return resultado, salida.getvalue()

    def test_menu_lista_pacientes_y_sale(self):
        salida = io.StringIO()
        with _entradas("1", "", "7"), redirect_stdout(salida):
            admin.menu_recepcionista({"nombre": "Recepción Central"})

        texto = salida.getvalue()
        self.assertIn("Ana Pérez", texto)
        self.assertIn("11111111", texto)
        self.assertIn("Sesión cerrada", texto)

    def test_menu_rechaza_opcion_invalida(self):
        salida = io.StringIO()
        with _entradas("99", "7"), redirect_stdout(salida):
            admin.menu_recepcionista({"nombre": "Recepción Central"})

        self.assertIn("inválida", salida.getvalue())

    def test_mostrar_doctores_incluye_horario_y_especialidad(self):
        _, texto = self._capturar(admin.mostrar_doctores)

        self.assertIn("Ana Torres", texto)
        self.assertIn("Psicología Clínica", texto)
        self.assertIn("09:00", texto)

    def test_mostrar_citas_sin_filtros(self):
        reserva = self._cita_confirmada()
        self._reservar(doctor_id=2, hora="11:00")

        resultado, texto = self._capturar(
            admin.mostrar_citas, "", "", "", ""
        )

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["total"], 2)
        self.assertIn("Ana Pérez", texto)
        self.assertIn("Ana Torres", texto)
        self.assertIn("confirmado", texto)
        self.assertIn("reservado", texto)
        self.assertIn(str(reserva["cita_id"]), texto)

    def test_mostrar_citas_aplica_filtro_de_estado(self):
        reserva = self._cita_confirmada()
        self._reservar(doctor_id=2, hora="11:00")

        resultado, texto = self._capturar(
            admin.mostrar_citas, "", "confirmado", "", ""
        )

        self.assertEqual(resultado["total"], 1)
        self.assertEqual(resultado["citas"][0]["cita_id"], reserva["cita_id"])
        self.assertIn("Ana Torres", texto)
        self.assertNotIn("Luis Mendoza", texto)

    def test_mostrar_citas_informa_si_no_hay_resultados(self):
        _, texto = self._capturar(admin.mostrar_citas, "", "", "", "")

        self.assertIn("No hay citas", texto)

    def test_cancelar_cita_confirmada_pide_confirmacion(self):
        reserva = self._cita_confirmada()

        resultado, texto = self._capturar(
            admin.cancelar_cita,
            "",
            "confirmado",
            "",
            "",
            str(reserva["cita_id"]),
            "s",
        )

        self.assertTrue(resultado["success"], resultado)
        self.assertIn("cancelada", texto.lower())
        self.assertEqual(
            listar_citas(estado="cancelado")["citas"][0]["cita_id"],
            reserva["cita_id"],
        )

    def test_cancelar_cita_abortada_no_cambia_el_estado(self):
        reserva = self._cita_confirmada()

        resultado, texto = self._capturar(
            admin.cancelar_cita,
            "",
            "",
            "",
            "",
            str(reserva["cita_id"]),
            "n",
        )

        self.assertFalse(resultado["success"])
        self.assertIn("no se canceló", texto.lower())
        self.assertEqual(listar_citas(estado="confirmado")["total"], 1)

    def test_cancelar_cita_no_confirmada_muestra_el_motivo(self):
        reserva = self._reservar()

        resultado, texto = self._capturar(
            admin.cancelar_cita,
            "",
            "",
            "",
            "",
            str(reserva["cita_id"]),
            "s",
        )

        self.assertFalse(resultado["success"])
        self.assertIn("confirmadas", texto)
        self.assertEqual(listar_citas(estado="reservado")["total"], 1)

    def test_cancelar_cita_muestra_solo_las_citas_filtradas(self):
        self._cita_confirmada(doctor_id=1, hora="10:00")
        self._reservar(doctor_id=2, hora="11:00")

        resultado, texto = self._capturar(
            admin.cancelar_cita, "", "confirmado", "", "", ""
        )

        self.assertFalse(resultado["success"])
        self.assertIn("Ana Torres", texto)
        self.assertNotIn("Luis Mendoza", texto)

    def test_cancelar_cita_rechaza_id_fuera_de_los_filtros(self):
        self._cita_confirmada(doctor_id=1, hora="10:00")
        reservada = self._reservar(doctor_id=2, hora="11:00")

        resultado, texto = self._capturar(
            admin.cancelar_cita,
            "",
            "confirmado",
            "",
            "",
            str(reservada["cita_id"]),
            "s",
        )

        self.assertFalse(resultado["success"])
        self.assertIn("no está entre los resultados", texto)
        self.assertEqual(listar_citas(estado="reservado")["total"], 1)

    def test_cancelar_cita_sin_resultados_no_pide_id(self):
        resultado, texto = self._capturar(
            admin.cancelar_cita, "", "", "", "99999999"
        )

        self.assertFalse(resultado["success"])
        self.assertIn("No hay citas", texto)

    def test_registrar_doctor_desde_el_menu(self):
        resultado, texto = self._capturar(
            admin.registrar_doctor,
            "Elena Ruiz",
            "Psicología Educativa",
            "09:00",
            "17:00",
            "",
        )

        self.assertTrue(resultado["success"], resultado)
        self.assertIn("Elena Ruiz", texto)
        self.assertEqual(listar_doctores()["total"], 11)

    def test_actualizar_doctor_con_campos_vacios_conserva_el_resto(self):
        resultado, texto = self._capturar(
            admin.actualizar_doctor,
            "1",
            "",
            "Terapia Cognitiva",
            "",
            "",
            "",
        )

        self.assertTrue(resultado["success"], resultado)
        self.assertIn("Terapia Cognitiva", texto)

        doctor = next(
            item for item in listar_doctores()["doctores"] if item["id"] == 1
        )
        self.assertEqual(doctor["nombre"], "Ana Torres")
        self.assertEqual(doctor["especialidad"], "Terapia Cognitiva")
        self.assertEqual(doctor["hora_inicio"], "09:00")
        self.assertEqual(doctor["hora_fin"], "17:00")

    def test_actualizar_doctor_avisa_conflicto_de_horario(self):
        self._cita_confirmada(doctor_id=1, hora="10:00")

        resultado, texto = self._capturar(
            admin.actualizar_doctor, "1", "", "", "11:00", "", ""
        )

        self.assertFalse(resultado["success"])
        self.assertIn("fuera del nuevo horario", texto)

        doctor = next(
            item for item in listar_doctores()["doctores"] if item["id"] == 1
        )
        self.assertEqual(doctor["hora_inicio"], "09:00")


if __name__ == "__main__":
    unittest.main()
