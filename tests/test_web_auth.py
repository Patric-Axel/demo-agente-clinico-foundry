import unittest

from base_web import (
    DNI_RECEPCIONISTA,
    PASSWORD_PACIENTE,
    PASSWORD_RECEPCIONISTA,
    BaseWebTest,
)

from consultorio.autenticacion.servicio import registrar_usuario


class AutenticacionWebTest(BaseWebTest):
    def test_portada_redirige_al_login(self):
        respuesta = self.client.get("/")
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/login", respuesta.headers["Location"])

    def test_login_se_renderiza(self):
        respuesta = self.client.get("/login")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("Inicia sesión", respuesta.get_data(as_text=True))

    def test_login_incorrecto_muestra_mensaje(self):
        token = self.token_csrf()
        respuesta = self.client.post(
            "/login",
            data={
                "dni": "99999999",
                "password": "incorrecta",
                "csrf_token": token,
            },
        )
        self.assertEqual(respuesta.status_code, 401)
        self.assertIn(
            "DNI o contraseña incorrectos",
            respuesta.get_data(as_text=True),
        )

    def test_login_bloquea_tras_cinco_intentos_fallidos(self):
        for _ in range(5):
            respuesta = self.client.post(
                "/login",
                data={
                    "dni": "99999999",
                    "password": "incorrecta",
                    "csrf_token": self.token_csrf(),
                },
            )
            self.assertEqual(respuesta.status_code, 401)

        respuesta = self.client.post(
            "/login",
            data={
                "dni": "99999999",
                "password": "incorrecta",
                "csrf_token": self.token_csrf(),
            },
        )
        self.assertEqual(respuesta.status_code, 429)
        self.assertIn(
            "Demasiados intentos fallidos",
            respuesta.get_data(as_text=True),
        )
        self.assertEqual(respuesta.headers.get("Retry-After"), "900")

    def test_login_y_recuperar_no_se_cachean(self):
        for ruta in ("/login", "/recuperar"):
            respuesta = self.client.get(ruta)
            self.assertEqual(respuesta.status_code, 200)
            self.assertEqual(
                respuesta.headers.get("Cache-Control"), "no-store"
            )

    def test_login_paciente_redirige_al_chat(self):
        paciente = self.crear_paciente()
        respuesta = self.iniciar_sesion(paciente["dni"], PASSWORD_PACIENTE)
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/paciente", respuesta.headers["Location"])
        self.assertEqual(self.sesion_usuario()["rol"], "paciente")

    def test_login_recepcionista_redirige_al_panel(self):
        respuesta = self.iniciar_sesion(
            DNI_RECEPCIONISTA, PASSWORD_RECEPCIONISTA
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/recepcion", respuesta.headers["Location"])
        self.assertEqual(self.sesion_usuario()["rol"], "recepcionista")

    def test_registro_crea_paciente_y_autentica(self):
        token = self.token_csrf()
        respuesta = self.client.post(
            "/registro",
            data={
                "dni": "33333333",
                "nombre": "Lucía Ramos",
                "telefono": "333333333",
                "email": "lucia@example.com",
                "password": PASSWORD_PACIENTE,
                "confirmacion": PASSWORD_PACIENTE,
                "csrf_token": token,
            },
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/paciente", respuesta.headers["Location"])

        usuario = self.sesion_usuario()
        self.assertEqual(usuario["dni"], "33333333")
        self.assertEqual(usuario["rol"], "paciente")

    def test_registro_rechaza_password_distinta(self):
        token = self.token_csrf()
        respuesta = self.client.post(
            "/registro",
            data={
                "dni": "33333333",
                "nombre": "Lucía Ramos",
                "telefono": "333333333",
                "email": "lucia@example.com",
                "password": PASSWORD_PACIENTE,
                "confirmacion": "otra-clave",
                "csrf_token": token,
            },
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn(
            "no coinciden", respuesta.get_data(as_text=True)
        )

    def test_registro_rechaza_dni_de_recepcion(self):
        token = self.token_csrf()
        respuesta = self.client.post(
            "/registro",
            data={
                "dni": DNI_RECEPCIONISTA,
                "nombre": "Recepción Falsa",
                "telefono": "700000000",
                "email": "falsa@example.com",
                "password": PASSWORD_PACIENTE,
                "confirmacion": PASSWORD_PACIENTE,
                "csrf_token": token,
            },
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn(
            "recepcionista", respuesta.get_data(as_text=True)
        )

    def test_logout_limpia_la_sesion(self):
        paciente = self.crear_paciente()
        self.iniciar_sesion(paciente["dni"], PASSWORD_PACIENTE)

        respuesta = self.cerrar_sesion()
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/login", respuesta.headers["Location"])
        self.assertIsNone(self.sesion_usuario())

    def test_csrf_rechaza_post_sin_token(self):
        respuesta = self.client.post(
            "/login", data={"dni": "11111111", "password": "x"}
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn(
            "token de seguridad", respuesta.get_data(as_text=True).lower()
        )

    def test_paciente_no_entra_al_panel_de_recepcion(self):
        paciente = self.crear_paciente()
        self.iniciar_sesion(paciente["dni"], PASSWORD_PACIENTE)

        respuesta = self.client.get("/recepcion")
        self.assertEqual(respuesta.status_code, 403)
        self.assertIn(
            "Acceso restringido", respuesta.get_data(as_text=True)
        )

    def test_recepcionista_no_entra_al_chat(self):
        self.iniciar_sesion(DNI_RECEPCIONISTA, PASSWORD_RECEPCIONISTA)

        respuesta = self.client.get("/paciente")
        self.assertEqual(respuesta.status_code, 403)

    def test_api_sin_sesion_devuelve_401(self):
        respuesta = self.client.post(
            "/api/chat",
            json={"mensaje": "Hola"},
            headers=self.cabeceras(),
        )
        self.assertEqual(respuesta.status_code, 401)

    def test_login_bloquea_dni_duplicado(self):
        resultado = registrar_usuario(
            "44444444",
            "Paciente Duplicado",
            "444444444",
            "duplicado@example.com",
            PASSWORD_PACIENTE,
        )
        self.assertTrue(resultado["success"], resultado)

        token = self.token_csrf()
        respuesta = self.client.post(
            "/registro",
            data={
                "dni": "44444444",
                "nombre": "Otro Nombre",
                "telefono": "444444445",
                "email": "otro@example.com",
                "password": PASSWORD_PACIENTE,
                "confirmacion": PASSWORD_PACIENTE,
                "csrf_token": token,
            },
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn(
            "Ya existe una cuenta", respuesta.get_data(as_text=True)
        )


if __name__ == "__main__":
    unittest.main()
