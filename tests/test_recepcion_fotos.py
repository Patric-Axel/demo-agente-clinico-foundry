import unittest

from base_recepcion import BaseRecepcionTest

from consultorio.datos.conexion import obtener_conexion
from consultorio.dominio.recepcion import actualizar_doctor, registrar_doctor


def _foto_guardada(doctor_id):
    with obtener_conexion() as conexion:
        fila = conexion.execute(
            "SELECT foto FROM doctores WHERE id = ?", (doctor_id,)
        ).fetchone()
    return fila["foto"]


class FotoDoctorTest(BaseRecepcionTest):
    def test_registra_doctor_con_foto(self):
        resultado = registrar_doctor(
            "Elena Ruiz", "Psicología Educativa", "09:00", "17:00",
            foto="elena-ruiz.jpg",
        )

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["doctor"]["foto"], "elena-ruiz.jpg")
        self.assertEqual(
            _foto_guardada(resultado["doctor"]["id"]), "elena-ruiz.jpg"
        )

    def test_la_foto_es_opcional(self):
        resultado = registrar_doctor(
            "Elena Ruiz", "Psicología Educativa", "09:00", "17:00"
        )

        self.assertTrue(resultado["success"], resultado)
        self.assertIsNone(resultado["doctor"]["foto"])

    def test_una_foto_vacia_se_guarda_como_nula(self):
        resultado = registrar_doctor(
            "Elena Ruiz", "Psicología Educativa", "09:00", "17:00",
            foto="   ",
        )

        self.assertTrue(resultado["success"], resultado)
        self.assertIsNone(resultado["doctor"]["foto"])

    def test_rechaza_foto_con_ruta(self):
        for foto in ("../secreto.jpg", "doctores/ana.jpg", "/etc/passwd.png"):
            with self.subTest(foto=foto):
                resultado = registrar_doctor(
                    "Elena Ruiz", "Psicología", "09:00", "17:00", foto=foto
                )
                self.assertFalse(resultado["success"])
                self.assertIn("foto", resultado["mensaje"].lower())

    def test_rechaza_extension_no_permitida(self):
        for foto in ("ana.gif", "ana.exe", "ana", "ana.jpg.php"):
            with self.subTest(foto=foto):
                resultado = registrar_doctor(
                    "Elena Ruiz", "Psicología", "09:00", "17:00", foto=foto
                )
                self.assertFalse(resultado["success"])
                self.assertIn("foto", resultado["mensaje"].lower())

    def test_rechaza_nombre_demasiado_largo(self):
        resultado = registrar_doctor(
            "Elena Ruiz", "Psicología", "09:00", "17:00",
            foto=("a" * 130) + ".jpg",
        )

        self.assertFalse(resultado["success"])
        self.assertIn("foto", resultado["mensaje"].lower())

    def test_actualiza_la_foto(self):
        resultado = actualizar_doctor(1, foto="nueva-foto.png")

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["doctor"]["foto"], "nueva-foto.png")
        self.assertEqual(_foto_guardada(1), "nueva-foto.png")

    def test_actualizar_sin_foto_conserva_la_actual(self):
        anterior = _foto_guardada(1)

        resultado = actualizar_doctor(1, nombre="Ana Torres V.")

        self.assertTrue(resultado["success"], resultado)
        self.assertEqual(resultado["doctor"]["foto"], anterior)

    def test_actualizar_con_foto_vacia_la_quita(self):
        resultado = actualizar_doctor(1, foto="")

        self.assertTrue(resultado["success"], resultado)
        self.assertIsNone(resultado["doctor"]["foto"])
        self.assertIsNone(_foto_guardada(1))


if __name__ == "__main__":
    unittest.main()
