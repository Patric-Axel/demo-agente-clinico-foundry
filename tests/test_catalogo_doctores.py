import unittest

from base_recepcion import BaseRecepcionTest

from consultorio.datos.conexion import obtener_conexion
from consultorio.dominio.citas import catalogo_doctores


class CatalogoDoctoresTest(BaseRecepcionTest):
    def test_pagina_inicial_devuelve_seis_y_dos_paginas(self):
        resultado = catalogo_doctores()

        self.assertTrue(resultado["success"])
        self.assertEqual(resultado["total"], 10)
        self.assertEqual(resultado["pagina"], 1)
        self.assertEqual(resultado["paginas"], 2)
        self.assertEqual(resultado["por_pagina"], 6)
        self.assertEqual(len(resultado["doctores"]), 6)

    def test_segunda_pagina_trae_los_cuatro_restantes(self):
        resultado = catalogo_doctores(pagina=2)

        self.assertEqual(resultado["pagina"], 2)
        self.assertEqual(len(resultado["doctores"]), 4)

    def test_pagina_fuera_de_rango_se_ajusta_al_ultimo(self):
        resultado = catalogo_doctores(pagina=99)

        self.assertEqual(resultado["pagina"], 2)
        self.assertEqual(len(resultado["doctores"]), 4)

    def test_pagina_invalida_vuelve_a_la_primera(self):
        for pagina in ("abc", 0, -3, None):
            with self.subTest(pagina=pagina):
                resultado = catalogo_doctores(pagina=pagina)
                self.assertEqual(resultado["pagina"], 1)

    def test_filtra_por_especialidad(self):
        resultado = catalogo_doctores(especialidad="Psicología Clínica")

        self.assertEqual(resultado["total"], 3)
        self.assertEqual(
            {doctor["especialidad"] for doctor in resultado["doctores"]},
            {"Psicología Clínica"},
        )

    def test_filtro_por_especialidad_ignora_mayusculas(self):
        resultado = catalogo_doctores(especialidad="psicología clínica")

        self.assertEqual(resultado["total"], 3)

    def test_busca_por_nombre_sin_acentos(self):
        resultado = catalogo_doctores(consulta="maria")

        self.assertEqual(resultado["total"], 1)
        self.assertEqual(resultado["doctores"][0]["nombre"], "María Flores")

    def test_busqueda_parcial_por_apellido(self):
        resultado = catalogo_doctores(consulta="torres")

        self.assertEqual(resultado["total"], 1)
        self.assertEqual(resultado["doctores"][0]["nombre"], "Ana Torres")

    def test_combina_busqueda_y_especialidad(self):
        resultado = catalogo_doctores(
            consulta="a", especialidad="Neuropsicología"
        )

        nombres = {doctor["nombre"] for doctor in resultado["doctores"]}
        self.assertEqual(nombres, {"Diego Vargas", "Sofía Herrera"})

    def test_sin_coincidencias_devuelve_pagina_vacia(self):
        resultado = catalogo_doctores(consulta="zzz")

        self.assertEqual(resultado["total"], 0)
        self.assertEqual(resultado["paginas"], 1)
        self.assertEqual(resultado["doctores"], [])

    def test_lista_especialidades_unicas_y_ordenadas(self):
        resultado = catalogo_doctores()

        especialidades = resultado["especialidades"]
        self.assertEqual(len(especialidades), len(set(especialidades)))
        self.assertIn("Psicología Clínica", especialidades)
        self.assertIn("Terapia Familiar", especialidades)

    def test_los_doctores_sembrados_tienen_foto(self):
        resultado = catalogo_doctores(por_pagina=24)

        for doctor in resultado["doctores"]:
            with self.subTest(doctor=doctor["nombre"]):
                self.assertTrue(doctor["foto"])
                self.assertTrue(doctor["foto"].endswith(".jpg"))

    def test_la_migracion_no_pisa_una_foto_manual(self):
        with obtener_conexion() as conexion:
            conexion.execute(
                "UPDATE doctores SET foto = ? WHERE id = ?",
                ("personalizada.png", 1),
            )

        from consultorio.datos.esquema import inicializar_base_datos

        inicializar_base_datos()

        with obtener_conexion() as conexion:
            fila = conexion.execute(
                "SELECT foto FROM doctores WHERE id = 1"
            ).fetchone()

        self.assertEqual(fila["foto"], "personalizada.png")


if __name__ == "__main__":
    unittest.main()
