import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from consultorio.agente.prompts import SYSTEM_PROMPT
from consultorio.agente.tools import crear_funciones
from consultorio.autenticacion.servicio import autenticar, registrar_usuario
from consultorio.datos import conexion
from consultorio.datos.conexion import obtener_conexion
from consultorio.datos.esquema import inicializar_base_datos
from consultorio.dominio.citas import (
    cancelar_cita,
    confirmar_cita,
    consultar_disponibilidad,
    listar_citas_paciente,
    reservar_cita,
)
from consultorio.dominio.recepcion import cancelar_cita_recepcionista

PASSWORD = "secreto123"


class BasePrueba(unittest.TestCase):
    def setUp(self):
        self._directorio = tempfile.TemporaryDirectory()
        conexion.DB_PATH = Path(self._directorio.name) / "prueba.db"
        inicializar_base_datos()

        self.paciente_id = self._crear_paciente(
            "11111111", "Paciente Uno", "111111111", "uno@example.com"
        )
        self.otro_paciente_id = self._crear_paciente(
            "22222222", "Paciente Dos", "222222222", "dos@example.com"
        )

        self.manana = (date.today() + timedelta(days=1)).isoformat()
        self.fecha_cancelable = (date.today() + timedelta(days=2)).isoformat()

    def tearDown(self):
        self._directorio.cleanup()

    def _crear_paciente(self, dni, nombre, telefono, email):
        resultado = registrar_usuario(dni, nombre, telefono, email, PASSWORD)
        self.assertTrue(resultado["success"], resultado)
        return resultado["usuario"]["id"]

    def _reservar(
        self, paciente_id=None, doctor_id=1, hora="10:00", fecha=None
    ):
        return reservar_cita(
            paciente_id or self.paciente_id,
            doctor_id,
            fecha or self.manana,
            hora,
        )

    def _confirmar(self, cita_id, paciente_id=None):
        return confirmar_cita(paciente_id or self.paciente_id, cita_id)

    def _crear_cita_confirmada_en(self, delta):
        """Inserta una cita confirmada a exactamente ``delta`` de ahora."""
        momento = (datetime.now() + delta).replace(second=0, microsecond=0)
        with obtener_conexion() as conexion:
            cursor = conexion.execute("""
                INSERT INTO citas
                    (paciente_id, doctor_id, fecha, hora, estado, creado_en)
                VALUES (?, ?, ?, ?, 'confirmado', ?)
            """, (
                self.paciente_id,
                1,
                momento.date().isoformat(),
                momento.strftime("%H:%M"),
                datetime.now().isoformat(timespec="seconds"),
            ))
        return cursor.lastrowid


class HorariosTest(BasePrueba):
    def test_rechaza_horas_no_exactas_o_fuera_de_rango(self):
        for hora in ("07:00", "08:30", "10:15", "18:00", "20:00"):
            resultado = self._reservar(doctor_id=2, hora=hora)
            self.assertFalse(resultado["success"], hora)

    def test_reserva_en_hora_valida(self):
        resultado = self._reservar(doctor_id=2, hora="08:00")
        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["estado"], "reservado")

    def test_respeta_horario_del_doctor(self):
        # Doctor 1 atiende 09:00-17:00.
        self.assertFalse(self._reservar(doctor_id=1, hora="08:00")["success"])
        # Doctor 3 atiende 10:00-18:00.
        self.assertFalse(self._reservar(doctor_id=3, hora="09:00")["success"])

    def test_ultima_sesion_termina_antes_del_cierre(self):
        # Doctor 3 cierra a las 18:00: 17:00 + 45 min = 17:45.
        self.assertTrue(self._reservar(doctor_id=3, hora="17:00")["success"])

    def test_rechaza_fecha_pasada(self):
        ayer = (date.today() - timedelta(days=1)).isoformat()
        resultado = reservar_cita(self.paciente_id, 1, ayer, "10:00")
        self.assertFalse(resultado["success"])


class ChoqueHorarioTest(BasePrueba):
    def test_choque_global_entre_doctores(self):
        primera = self._reservar(doctor_id=1, hora="10:00")
        self.assertTrue(primera["success"], primera)

        segunda = self._reservar(
            paciente_id=self.otro_paciente_id,
            doctor_id=2,
            hora="10:00",
        )
        self.assertFalse(segunda["success"], segunda)

    def test_disponibilidad_excluye_horario_de_otro_doctor(self):
        self.assertTrue(self._reservar(doctor_id=1, hora="10:00")["success"])

        disponibilidad = consultar_disponibilidad(2, self.manana)
        self.assertTrue(disponibilidad["success"], disponibilidad)
        self.assertNotIn("10:00", disponibilidad["slots_disponibles"])

    def test_cancelar_libera_el_horario(self):
        reserva = self._reservar(
            doctor_id=1, hora="10:00", fecha=self.fecha_cancelable
        )
        self.assertTrue(self._confirmar(reserva["cita_id"])["success"])
        self.assertTrue(
            cancelar_cita(self.paciente_id, reserva["cita_id"])["success"]
        )

        segunda = self._reservar(
            paciente_id=self.otro_paciente_id,
            doctor_id=2,
            hora="10:00",
            fecha=self.fecha_cancelable,
        )
        self.assertTrue(segunda["success"], segunda)

    def test_reserva_expirada_libera_el_horario(self):
        reserva = self._reservar(doctor_id=1, hora="10:00")
        self._marcar_expirada(reserva["cita_id"])

        segunda = self._reservar(
            paciente_id=self.otro_paciente_id,
            doctor_id=2,
            hora="10:00",
        )
        self.assertTrue(segunda["success"], segunda)

    def _marcar_expirada(self, cita_id):
        pasado = (datetime.now() - timedelta(minutes=1)).isoformat(
            timespec="seconds"
        )
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE citas SET reserva_expira_en = ? WHERE id = ?",
                (pasado, cita_id),
            )


class ReservaConfirmacionTest(BasePrueba):
    def test_no_se_confirma_una_reserva_ajena(self):
        reserva = self._reservar()
        resultado = self._confirmar(
            reserva["cita_id"], paciente_id=self.otro_paciente_id
        )
        self.assertFalse(resultado["success"])

    def test_no_se_confirma_una_reserva_expirada(self):
        reserva = self._reservar()
        pasado = (datetime.now() - timedelta(minutes=1)).isoformat(
            timespec="seconds"
        )
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE citas SET reserva_expira_en = ? WHERE id = ?",
                (pasado, reserva["cita_id"]),
            )

        resultado = self._confirmar(reserva["cita_id"])
        self.assertFalse(resultado["success"])

    def test_confirmar_dos_veces_falla(self):
        reserva = self._reservar()
        self.assertTrue(self._confirmar(reserva["cita_id"])["success"])
        self.assertFalse(self._confirmar(reserva["cita_id"])["success"])

    def test_mis_datos_solo_del_paciente_autenticado(self):
        funciones = crear_funciones(self.paciente_id)
        datos = funciones["mis_datos"]()
        self.assertTrue(datos["success"], datos)
        self.assertEqual(datos["paciente"]["dni"], "11111111")

    def test_mis_citas_no_mezcla_pacientes(self):
        self.assertTrue(self._reservar()["success"])
        self.assertTrue(
            self._reservar(
                paciente_id=self.otro_paciente_id,
                doctor_id=2,
                hora="11:00",
            )["success"]
        )

        citas = listar_citas_paciente(self.paciente_id)
        self.assertEqual(citas["total"], 1)
        self.assertEqual(citas["citas"][0]["hora"], "10:00")


class CancelacionTest(BasePrueba):
    def test_no_se_cancela_una_reserva_temporal(self):
        reserva = self._reservar()
        resultado = cancelar_cita(self.paciente_id, reserva["cita_id"])
        self.assertFalse(resultado["success"])

    def test_se_cancela_solo_una_cita_confirmada(self):
        reserva = self._reservar(fecha=self.fecha_cancelable)
        self.assertTrue(self._confirmar(reserva["cita_id"])["success"])

        self.assertTrue(
            cancelar_cita(self.paciente_id, reserva["cita_id"])["success"]
        )
        self.assertFalse(
            cancelar_cita(self.paciente_id, reserva["cita_id"])["success"]
        )

    def test_no_se_cancela_una_cita_ajena(self):
        reserva = self._reservar()
        self.assertTrue(self._confirmar(reserva["cita_id"])["success"])

        resultado = cancelar_cita(
            self.otro_paciente_id, reserva["cita_id"]
        )
        self.assertFalse(resultado["success"])

    def test_no_se_cancela_confirmada_con_menos_de_24_horas(self):
        cita_id = self._crear_cita_confirmada_en(timedelta(hours=23))

        resultado = cancelar_cita(self.paciente_id, cita_id)

        self.assertFalse(resultado["success"])
        self.assertIn("24 horas", resultado["mensaje"])
        self.assertIn("recepción", resultado["mensaje"].lower())

        with obtener_conexion() as conexion:
            estado = conexion.execute(
                "SELECT estado FROM citas WHERE id = ?", (cita_id,)
            ).fetchone()["estado"]

        self.assertEqual(estado, "confirmado")

    def test_se_cancela_confirmada_con_mas_de_24_horas(self):
        cita_id = self._crear_cita_confirmada_en(timedelta(hours=25))

        resultado = cancelar_cita(self.paciente_id, cita_id)

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["estado"], "cancelado")

    def test_recepcion_si_puede_cancelar_con_menos_de_24_horas(self):
        cita_id = self._crear_cita_confirmada_en(timedelta(hours=23))

        resultado = cancelar_cita_recepcionista(cita_id)

        self.assertTrue(resultado["success"], resultado)


class AutenticacionTest(BasePrueba):
    def test_login_correcto(self):
        resultado = autenticar("11111111", PASSWORD)
        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["usuario"]["dni"], "11111111")

    def test_login_con_password_incorrecta(self):
        resultado = autenticar("11111111", "otra-clave")
        self.assertFalse(resultado["success"])

    def test_login_de_cuenta_inexistente(self):
        self.assertFalse(autenticar("99999999", PASSWORD)["success"])

    def test_no_permite_dni_duplicado(self):
        resultado = registrar_usuario(
            "11111111",
            "Otro Nombre",
            "999999999",
            "otro@example.com",
            PASSWORD,
        )
        self.assertFalse(resultado["success"])

    def test_no_permite_email_duplicado(self):
        resultado = registrar_usuario(
            "33333333", "Otro Nombre", "999999999", "uno@example.com", PASSWORD
        )
        self.assertFalse(resultado["success"])

    def test_password_no_se_guarda_en_claro(self):
        with obtener_conexion() as conexion:
            fila = conexion.execute(
                "SELECT password_hash, password_salt FROM pacientes "
                "WHERE dni = ?",
                ("11111111",),
            ).fetchone()

        self.assertTrue(fila["password_hash"])
        self.assertTrue(fila["password_salt"])
        self.assertNotEqual(fila["password_hash"], PASSWORD)

    def test_valida_password_corta(self):
        resultado = registrar_usuario(
            "44444444",
            "Otro Nombre",
            "999999999",
            "corto@example.com",
            "corta",
        )
        self.assertFalse(resultado["success"])


class PromptAgenteTest(unittest.TestCase):
    def test_indica_derivar_a_recepcion_si_faltan_menos_de_24_horas(self):
        texto = SYSTEM_PROMPT.lower()

        self.assertIn("24 horas", texto)
        self.assertIn("recepción", texto)


if __name__ == "__main__":
    unittest.main()
