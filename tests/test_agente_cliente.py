import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from consultorio.agente import cliente
from consultorio.agente.tools import TOOLS


def _llamada(nombre, argumentos, call_id):
    return SimpleNamespace(
        type="function_call",
        name=nombre,
        arguments=json.dumps(argumentos),
        call_id=call_id,
    )


class RespuestaFalsa:
    """Imita lo mínimo que usa ``Conversacion`` de una respuesta de Foundry."""

    def __init__(self, id_respuesta, salidas=None, texto=""):
        self.id = id_respuesta
        self.output = salidas or []
        self.output_text = texto


class ClienteFalso:
    """Cliente de respuestas guionizado; no hace ninguna llamada de red."""

    def __init__(self, respuestas):
        self._respuestas = list(respuestas)
        self.llamadas = []
        self.responses = SimpleNamespace(create=self._crear)

    def _crear(self, **parametros):
        self.llamadas.append(parametros)
        if not self._respuestas:
            raise AssertionError("No quedan respuestas en el cliente falso.")
        return self._respuestas.pop(0)


class ConversacionTest(unittest.TestCase):
    def setUp(self):
        self.funciones = {}
        parche = patch(
            "consultorio.agente.cliente.crear_funciones",
            return_value=self.funciones,
        )
        parche.start()
        self.addCleanup(parche.stop)

    def preguntar(self, respuestas, mensaje="Hola", ultima=None):
        cliente_falso = ClienteFalso(respuestas)
        with patch(
            "consultorio.agente.cliente.obtener_cliente",
            return_value=cliente_falso,
        ):
            conversacion = cliente.Conversacion(ultima)
            texto = conversacion.preguntar(mensaje, 7)
        return conversacion, cliente_falso, texto

    def test_primera_peticion_incluye_tools_e_instrucciones(self):
        conversacion, cliente_falso, texto = self.preguntar(
            [RespuestaFalsa("r1", texto="Hola, soy Alicia.")]
        )

        self.assertEqual(texto, "Hola, soy Alicia.")
        self.assertEqual(conversacion.ultima_respuesta_id, "r1")

        primera = cliente_falso.llamadas[0]
        self.assertEqual(primera["model"], cliente.MODEL)
        self.assertEqual(primera["input"], "Hola")
        self.assertEqual(primera["tools"], TOOLS)
        self.assertTrue(
            primera["instructions"].startswith(cliente.SYSTEM_PROMPT)
        )
        self.assertIn("Fecha de hoy", primera["instructions"])
        self.assertNotIn("previous_response_id", primera)

    def test_reutiliza_el_hilo_previo(self):
        _, cliente_falso, _ = self.preguntar(
            [RespuestaFalsa("r1", texto="Seguimos.")],
            ultima="resp-previo",
        )

        self.assertEqual(
            cliente_falso.llamadas[0]["previous_response_id"],
            "resp-previo",
        )

    def test_encadena_dos_rondas_reenviando_tools(self):
        self.funciones["consultar_disponibilidad"] = lambda **kwargs: {
            "success": True,
            "slots": ["10:00"],
        }
        self.funciones["reservar_cita"] = lambda **kwargs: {
            "success": True,
            "cita_id": 12,
        }

        respuestas = [
            RespuestaFalsa("r1", [
                _llamada(
                    "consultar_disponibilidad",
                    {"doctor_id": 1, "fecha": "2026-12-10"},
                    "c1",
                ),
            ]),
            RespuestaFalsa("r2", [
                _llamada(
                    "reservar_cita",
                    {
                        "doctor_id": 1,
                        "fecha": "2026-12-10",
                        "hora": "10:00",
                    },
                    "c2",
                ),
            ]),
            RespuestaFalsa("r3", texto="Reserva creada."),
        ]

        conversacion, cliente_falso, texto = self.preguntar(respuestas)

        self.assertEqual(texto, "Reserva creada.")
        self.assertEqual(conversacion.ultima_respuesta_id, "r3")
        self.assertEqual(len(cliente_falso.llamadas), 3)

        # La regresión: cada ronda debe reenviar tools e instructions.
        for numero in (1, 2):
            peticion = cliente_falso.llamadas[numero]
            self.assertEqual(peticion["model"], cliente.MODEL)
            self.assertEqual(peticion["tools"], TOOLS)
            self.assertIn("Fecha de hoy", peticion["instructions"])

        self.assertEqual(
            cliente_falso.llamadas[1]["previous_response_id"], "r1"
        )
        self.assertEqual(
            cliente_falso.llamadas[2]["previous_response_id"], "r2"
        )

        salida_1 = cliente_falso.llamadas[1]["input"][0]
        self.assertEqual(salida_1["type"], "function_call_output")
        self.assertEqual(salida_1["call_id"], "c1")
        self.assertEqual(
            json.loads(salida_1["output"])["slots"], ["10:00"]
        )

        salida_2 = cliente_falso.llamadas[2]["input"][0]
        self.assertEqual(salida_2["call_id"], "c2")
        self.assertEqual(json.loads(salida_2["output"])["cita_id"], 12)

    def test_ejecuta_varias_llamadas_en_la_misma_respuesta(self):
        self.funciones["listar_doctores"] = lambda **kwargs: {
            "success": True
        }
        self.funciones["mis_citas"] = lambda **kwargs: {"success": True}

        respuestas = [
            RespuestaFalsa("r1", [
                _llamada("listar_doctores", {}, "c1"),
                _llamada("mis_citas", {}, "c2"),
            ]),
            RespuestaFalsa("r2", texto="Listo."),
        ]

        _, cliente_falso, _ = self.preguntar(respuestas)

        salidas = cliente_falso.llamadas[1]["input"]
        self.assertEqual(
            [salida["call_id"] for salida in salidas], ["c1", "c2"]
        )

    def test_argumentos_invalidos_devuelven_error_controlado(self):
        llamada = SimpleNamespace(
            type="function_call",
            name="listar_doctores",
            arguments="{esto no es json",
            call_id="c1",
        )
        respuestas = [
            RespuestaFalsa("r1", [llamada]),
            RespuestaFalsa("r2", texto="Fin."),
        ]

        _, cliente_falso, _ = self.preguntar(respuestas)

        salida = cliente_falso.llamadas[1]["input"][0]
        resultado = json.loads(salida["output"])
        self.assertFalse(resultado["success"])
        self.assertIn("Argumentos inválidos", resultado["mensaje"])

    def test_argumentos_que_no_son_objeto_devuelven_error(self):
        respuestas = [
            RespuestaFalsa("r1", [
                _llamada("listar_doctores", [1, 2], "c1"),
            ]),
            RespuestaFalsa("r2", texto="Fin."),
        ]

        _, cliente_falso, _ = self.preguntar(respuestas)

        salida = cliente_falso.llamadas[1]["input"][0]
        resultado = json.loads(salida["output"])
        self.assertFalse(resultado["success"])
        self.assertIn("objeto JSON", resultado["mensaje"])

    def test_herramienta_desconocida_devuelve_error(self):
        respuestas = [
            RespuestaFalsa("r1", [
                _llamada("no_existe", {}, "c1"),
            ]),
            RespuestaFalsa("r2", texto="Fin."),
        ]

        _, cliente_falso, _ = self.preguntar(respuestas)

        salida = cliente_falso.llamadas[1]["input"][0]
        resultado = json.loads(salida["output"])
        self.assertFalse(resultado["success"])
        self.assertIn("Herramienta desconocida", resultado["mensaje"])

    def test_error_de_la_herramienta_no_rompe_la_conversacion(self):
        def falla(**kwargs):
            raise RuntimeError("boom")

        self.funciones["listar_doctores"] = falla
        respuestas = [
            RespuestaFalsa("r1", [
                _llamada("listar_doctores", {}, "c1"),
            ]),
            RespuestaFalsa("r2", texto="Fin."),
        ]

        _, cliente_falso, _ = self.preguntar(respuestas)

        salida = cliente_falso.llamadas[1]["input"][0]
        resultado = json.loads(salida["output"])
        self.assertFalse(resultado["success"])
        self.assertIn("Error al ejecutar", resultado["mensaje"])

    def test_tope_de_seis_rondas(self):
        self.funciones["listar_doctores"] = lambda **kwargs: {
            "success": True
        }
        respuestas = [
            RespuestaFalsa(
                f"r{numero}",
                [_llamada("listar_doctores", {}, f"c{numero}")],
            )
            for numero in range(1, 8)
        ]

        conversacion, cliente_falso, texto = self.preguntar(respuestas)

        # Una llamada inicial + seis rondas de herramientas.
        self.assertEqual(len(cliente_falso.llamadas), 7)
        self.assertEqual(conversacion.ultima_respuesta_id, "r7")
        self.assertEqual(texto, "(El modelo no devolvió texto.)")


if __name__ == "__main__":
    unittest.main()
