import io
import shutil
import tempfile
from datetime import timedelta
from PIL import Image

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db.models import ProtectedError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import FranquiciaTCGForm, TorneoTCGForm
from .models import FranquiciaTCG, TorneoTCG


def generar_imagen_prueba(nombre="test.png", formato="PNG", size=(20, 20)):
    buffer = io.BytesIO()
    img = Image.new("RGB", size, color=(255, 203, 5))
    img.save(buffer, format=formato)
    buffer.seek(0)
    return SimpleUploadedFile(nombre, buffer.read(), content_type=f"image/{formato.lower()}")


class CatalogoTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.temp_media = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp_media, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.staff_user = User.objects.create_user(
            username="juez", password="password123", is_staff=True
        )
        self.player_user = User.objects.create_user(
            username="jugador", password="password123", is_staff=False
        )
        self.franquicia = FranquiciaTCG.objects.create(
            nombre="Pokémon TCG",
            editorial="The Pokémon Company",
            descripcion="Torneos oficiales Pokémon.",
        )
        ahora = timezone.now()
        for idx in range(1, 9):
            TorneoTCG.objects.create(
                codigo=f"PKM-00{idx}",
                nombre=f"Torneo Liga #{idx}",
                franquicia=self.franquicia,
                formato="Standard",
                fecha_evento=ahora + timedelta(days=idx),
                lugar="La Ira (Chillán)",
                precio_inscripcion=5000 + idx * 500,
                cupos_maximos=20,
                cupos_disponibles=15,
                activo=True,
            )

    def test_modelo_protect_y_campos_multimedia(self):
        self.assertTrue(hasattr(TorneoTCG, "afiche"))
        self.assertTrue(hasattr(FranquiciaTCG, "logo"))
        with self.assertRaises(ProtectedError):
            self.franquicia.delete()

    def test_catalogo_paginacion_filtros_y_busqueda(self):
        resp_p1 = self.client.get(reverse("catalogo:lista"))
        self.assertEqual(resp_p1.status_code, 200)
        self.assertEqual(len(resp_p1.context["torneos"]), 6)
        self.assertEqual(resp_p1.context["total_resultados"], 8)
        self.assertTrue(resp_p1.context["page_obj"].has_next())

        resp_p2 = self.client.get(reverse("catalogo:lista"), {"page": 2})
        self.assertEqual(resp_p2.status_code, 200)
        self.assertEqual(len(resp_p2.context["torneos"]), 2)

        resp_q = self.client.get(reverse("catalogo:lista"), {"q": "PKM-007"})
        self.assertEqual(resp_q.context["total_resultados"], 1)
        self.assertContains(resp_q, "Torneo Liga #7")

    def test_acceso_restringido_a_staff(self):
        self.client.login(username="jugador", password="password123")
        for url_name in ("catalogo:gestion", "catalogo:crear", "catalogo:franquicia_gestion", "catalogo:franquicia_crear"):
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 302)

    def test_torneo_form_render_enctype_y_validacion(self):
        self.client.login(username="juez", password="password123")
        resp = self.client.get(reverse("catalogo:crear"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'enctype="multipart/form-data"')

        form_invalido = TorneoTCGForm(
            data={
                "codigo": "ab",
                "nombre": "Torneo Test",
                "franquicia": self.franquicia.id,
                "formato": "Standard",
                "fecha_evento": "2026-12-20T15:00",
                "lugar": "La Ira",
                "precio_inscripcion": 5000,
                "cupos_maximos": 16,
                "cupos_disponibles": 20,
                "estado": "programado",
            }
        )
        self.assertFalse(form_invalido.is_valid())
        self.assertIn("codigo", form_invalido.errors)
        self.assertIn("cupos_disponibles", form_invalido.errors)

    def test_torneo_crear_y_editar_con_imagen(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.login(username="juez", password="password123")
            afiche = generar_imagen_prueba("afiche_torneo.png")
            resp = self.client.post(
                reverse("catalogo:crear"),
                data={
                    "codigo": "NEW-999",
                    "nombre": "Torneo Con Afiche",
                    "franquicia": self.franquicia.id,
                    "formato": "Standard",
                    "fecha_evento": "2026-12-25T16:00",
                    "lugar": "Suna Senso (Chillán)",
                    "precio_inscripcion": 6000,
                    "cupos_maximos": 24,
                    "cupos_disponibles": 20,
                    "estado": "programado",
                    "activo": "on",
                    "afiche": afiche,
                },
            )
            self.assertRedirects(resp, reverse("catalogo:gestion"))
            torneo = TorneoTCG.objects.get(codigo="NEW-999")
            self.assertTrue(bool(torneo.afiche.name))

            nuevo_afiche = generar_imagen_prueba("afiche_editado.jpg", formato="JPEG")
            resp_edit = self.client.post(
                reverse("catalogo:editar", args=[torneo.pk]),
                data={
                    "codigo": "NEW-999",
                    "nombre": "Torneo Con Afiche Editado",
                    "franquicia": self.franquicia.id,
                    "formato": "Expanded",
                    "fecha_evento": "2026-12-26T17:00",
                    "lugar": "Rey Mago (Chillán)",
                    "precio_inscripcion": 7000,
                    "cupos_maximos": 24,
                    "cupos_disponibles": 18,
                    "estado": "programado",
                    "activo": "on",
                    "afiche": nuevo_afiche,
                },
            )
            self.assertRedirects(resp_edit, reverse("catalogo:gestion"))
            torneo.refresh_from_db()
            self.assertEqual(torneo.nombre, "Torneo Con Afiche Editado")
            self.assertIn("afiche_editado", torneo.afiche.name)

    def test_franquicia_crud_completo_y_baja_logica_protect(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.login(username="juez", password="password123")

            # Crear franquicia desde el sitio con logo multimedia
            logo = generar_imagen_prueba("lorcana_logo.png")
            resp_create = self.client.post(
                reverse("catalogo:franquicia_crear"),
                data={
                    "nombre": "Disney Lorcana",
                    "editorial": "Ravensburger",
                    "descripcion": "Juego de cartas Disney.",
                    "logo": logo,
                    "activo": "on",
                },
            )
            self.assertRedirects(resp_create, reverse("catalogo:franquicia_gestion"))
            franq = FranquiciaTCG.objects.get(nombre="Disney Lorcana")
            self.assertTrue(bool(franq.logo.name))

            # Editar franquicia desde el sitio
            resp_edit = self.client.post(
                reverse("catalogo:franquicia_editar", args=[franq.pk]),
                data={
                    "nombre": "Disney Lorcana TCG",
                    "editorial": "Ravensburger",
                    "descripcion": "Reglamento actualizado.",
                    "activo": "on",
                },
            )
            self.assertRedirects(resp_edit, reverse("catalogo:franquicia_gestion"))
            franq.refresh_from_db()
            self.assertEqual(franq.nombre, "Disney Lorcana TCG")

            # Eliminar franquicia sin torneos asociados -> borrado definitivo
            resp_del = self.client.post(
                reverse("catalogo:franquicia_eliminar", args=[franq.pk]),
                data={"accion_baja": "eliminar"},
            )
            self.assertRedirects(resp_del, reverse("catalogo:franquicia_gestion"))
            self.assertFalse(FranquiciaTCG.objects.filter(pk=franq.pk).exists())

            # Eliminar franquicia CON torneos asociados -> baja lógica respetando PROTECT
            resp_protect = self.client.post(
                reverse("catalogo:franquicia_eliminar", args=[self.franquicia.pk]),
                data={"accion_baja": "eliminar"},
            )
            self.assertRedirects(resp_protect, reverse("catalogo:franquicia_gestion"))
            self.franquicia.refresh_from_db()
            self.assertFalse(self.franquicia.activo)

    def test_franquicia_form_validacion_nombre_duplicado(self):
        form = FranquiciaTCGForm(
            data={
                "nombre": "pokémon tcg",
                "editorial": "Nintendo",
                "descripcion": "Duplicado.",
                "activo": True,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("nombre", form.errors)

    def test_comando_poblar_datos(self):
        call_command("poblar_datos")
        self.assertGreaterEqual(FranquiciaTCG.objects.count(), 5)
        self.assertGreaterEqual(TorneoTCG.objects.count(), 9)
        self.assertTrue(User.objects.filter(username="admin", is_superuser=True).exists())
        self.assertTrue(User.objects.filter(username="jugador1").exists())
        consultor = User.objects.get(username="consultor")
        self.assertTrue(consultor.is_staff)
        self.assertFalse(consultor.is_superuser)
        grupo = Group.objects.get(name="Consultores de Catalogo")
        self.assertEqual(
            set(grupo.permissions.values_list("codename", flat=True)),
            {"view_franquiciatcg", "view_torneotcg"},
        )
        self.assertEqual(
            set(consultor.groups.values_list("name", flat=True)),
            {grupo.name},
        )

    def test_consultor_solo_puede_visualizar_en_admin(self):
        call_command("poblar_datos")
        self.client.login(username="consultor", password="consultor123")

        listado = self.client.get(reverse("admin:catalogo_torneotcg_changelist"))
        crear = self.client.get(reverse("admin:catalogo_torneotcg_add"))
        torneo = TorneoTCG.objects.first()
        editar_get = self.client.get(
            reverse("admin:catalogo_torneotcg_change", args=[torneo.pk])
        )
        editar_post = self.client.post(
            reverse("admin:catalogo_torneotcg_change", args=[torneo.pk]),
            {"nombre": "Intento de cambio"},
        )

        self.assertEqual(listado.status_code, 200)
        self.assertEqual(crear.status_code, 403)
        self.assertEqual(editar_get.status_code, 200)
        self.assertEqual(editar_post.status_code, 403)

    def test_api_restriccion_permisos_consultor_y_jugador(self):
        call_command("poblar_datos")

        # Usuario anónimo bloqueado
        resp_anon = self.client.get("/api/torneos/")
        self.assertEqual(resp_anon.status_code, 401)

        # Usuario sin permisos de grupo bloqueado incluso en GET
        self.client.login(username="jugador1", password="jugador123")
        resp_jug = self.client.get("/api/torneos/")
        self.assertEqual(resp_jug.status_code, 403)

        # Usuario consultor (grupo con view_*) puede leer (GET), pero no mutar (POST/PUT/PATCH/DELETE)
        self.client.login(username="consultor", password="consultor123")
        self.assertEqual(self.client.get("/api/torneos/").status_code, 200)
        self.assertEqual(self.client.get("/api/franquicias/").status_code, 200)

        torneo = TorneoTCG.objects.first()
        self.assertEqual(
            self.client.post(
                "/api/torneos/",
                {"codigo": "API-01", "nombre": "No permitido"},
                content_type="application/json",
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/torneos/{torneo.pk}/",
                {"nombre": "Cambio denegado"},
                content_type="application/json",
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.delete(f"/api/torneos/{torneo.pk}/").status_code,
            403,
        )

    def test_api_jwt_emite_renueva_y_valida_token_segun_permisos(self):
        call_command("poblar_datos")

        for url in ("/api/torneos/", "/api/franquicias/"):
            self.assertEqual(self.client.get(url).status_code, 401)
            self.assertEqual(
                self.client.get(url, HTTP_AUTHORIZATION="Bearer invalido").status_code,
                401,
            )

        respuesta = self.client.post(
            "/api/token/",
            {"username": "consultor", "password": "consultor123"},
            content_type="application/json",
        )
        self.assertEqual(respuesta.status_code, 200)
        tokens = respuesta.json()
        renovacion = self.client.post(
            "/api/token/refresh/",
            {"refresh": tokens["refresh"]},
            content_type="application/json",
        )
        self.assertEqual(renovacion.status_code, 200)

        for token in (tokens["access"], renovacion.json()["access"]):
            for url in ("/api/torneos/", "/api/franquicias/"):
                self.assertEqual(
                    self.client.get(url, HTTP_AUTHORIZATION=f"Bearer {token}").status_code,
                    200,
                )
        self.assertEqual(
            self.client.post(
                "/api/torneos/",
                {},
                content_type="application/json",
                HTTP_AUTHORIZATION=f"Bearer {tokens['access']}",
            ).status_code,
            403,
        )

    def test_api_crud_completo_admin(self):
        call_command("poblar_datos")
        self.client.login(username="admin", password="admin")

        # POST (Create) Franquicia
        resp_f_post = self.client.post(
            "/api/franquicias/",
            {
                "nombre": "Digimon Card Game",
                "editorial": "Bandai",
                "descripcion": "Juego TCG Digimon.",
                "activo": True,
            },
            content_type="application/json",
        )
        self.assertEqual(resp_f_post.status_code, 201)
        franq_id = resp_f_post.json()["id"]

        # POST (Create) Torneo
        resp_t_post = self.client.post(
            "/api/torneos/",
            {
                "codigo": "DGM-001",
                "nombre": "Torneo Digimon API",
                "franquicia": franq_id,
                "formato": "Standard",
                "fecha_evento": "2026-12-28T16:00:00Z",
                "lugar": "La Ira (Chillán)",
                "precio_inscripcion": "5000",
                "cupos_maximos": 16,
                "cupos_disponibles": 12,
                "estado": "programado",
                "destacado": False,
                "activo": True,
            },
            content_type="application/json",
        )
        self.assertEqual(resp_t_post.status_code, 201)
        torneo_id = resp_t_post.json()["id"]

        # GET (Read)
        resp_t_get = self.client.get(f"/api/torneos/{torneo_id}/")
        self.assertEqual(resp_t_get.status_code, 200)
        self.assertEqual(resp_t_get.json()["franquicia_nombre"], "Digimon Card Game")

        # PATCH (Partial Update)
        resp_t_patch = self.client.patch(
            f"/api/torneos/{torneo_id}/",
            {"cupos_disponibles": 10},
            content_type="application/json",
        )
        self.assertEqual(resp_t_patch.status_code, 200)
        self.assertEqual(resp_t_patch.json()["cupos_disponibles"], 10)

        # PUT (Full Update)
        payload_put = resp_t_patch.json()
        payload_put["nombre"] = "Torneo Digimon API Actualizado"
        resp_t_put = self.client.put(
            f"/api/torneos/{torneo_id}/",
            payload_put,
            content_type="application/json",
        )
        self.assertEqual(resp_t_put.status_code, 200)
        self.assertEqual(resp_t_put.json()["nombre"], "Torneo Digimon API Actualizado")

        # PROTECT en Franquicia con torneo asociado -> 409 Conflict
        resp_f_protect = self.client.delete(f"/api/franquicias/{franq_id}/")
        self.assertEqual(resp_f_protect.status_code, 409)

        # DELETE (Delete) Torneo y luego Franquicia
        self.assertEqual(self.client.delete(f"/api/torneos/{torneo_id}/").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/franquicias/{franq_id}/").status_code, 204)

    def test_jwt_token_y_acceso_api(self):
        call_command("poblar_datos")

        # Sin token JWT -> acceso denegado (401 Unauthorized)
        resp_sin_token = self.client.get("/api/torneos/")
        self.assertEqual(resp_sin_token.status_code, 401)

        # Obtener par de tokens para usuario consultor
        resp_token = self.client.post(
            "/api/token/",
            {"username": "consultor", "password": "consultor123"},
            content_type="application/json",
        )
        self.assertEqual(resp_token.status_code, 200)
        tokens = resp_token.json()
        self.assertIn("access", tokens)
        self.assertIn("refresh", tokens)

        # Consumir API con Bearer token (GET permitido para consultor, POST denegado 403)
        headers = {"HTTP_AUTHORIZATION": f"Bearer {tokens['access']}"}
        self.assertEqual(self.client.get("/api/torneos/", **headers).status_code, 200)
        self.assertEqual(
            self.client.post(
                "/api/torneos/",
                {"codigo": "JWT-01", "nombre": "Bloqueado"},
                content_type="application/json",
                **headers,
            ).status_code,
            403,
        )

        # Refrescar access token
        resp_refresh = self.client.post(
            "/api/token/refresh/",
            {"refresh": tokens["refresh"]},
            content_type="application/json",
        )
        self.assertEqual(resp_refresh.status_code, 200)
        self.assertIn("access", resp_refresh.json())
