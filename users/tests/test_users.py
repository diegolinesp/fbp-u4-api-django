from unittest.mock import patch

from django.db import IntegrityError, OperationalError
from rest_framework.test import APITestCase

from users.models import User


class UserApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create(username='ana_99', email='ana@example.com',
                                        full_name='Ana López')
        self.url = f'/users/{self.user.id}/'
        self.nuevo = {'username': 'luis', 'email': 'luis@example.com',
                      'full_name': 'Luis Gil'}

    # ---------- CRUD ----------

    def test_crear_usuario(self):
        r = self.client.post('/users/', self.nuevo)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['username'], 'luis')
        self.assertTrue(User.objects.filter(id=r.json()['id']).exists())

    def test_listar_usuarios_paginados(self):
        User.objects.create(**self.nuevo)
        r = self.client.get('/users/?limit=1')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['count'], 2)
        self.assertEqual(len(r.json()['results']), 1)

    def test_obtener_usuario(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['email'], 'ana@example.com')

    def test_usuario_inexistente_404(self):
        self.assertEqual(self.client.get('/users/0/').status_code, 404)
        self.assertEqual(self.client.delete('/users/0/').status_code, 404)

    def test_put_sustituye_usuario(self):
        # El username no cambia: no debe chocar consigo mismo
        r = self.client.put(self.url, {'username': 'ana_99', 'email': 'nueva@example.com',
                                       'full_name': 'Ana'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['email'], 'nueva@example.com')

    def test_put_sin_full_name_lo_deja_a_null(self):
        r = self.client.put(self.url, {'username': 'ana_99', 'email': 'ana@example.com'})
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.json()['full_name'])

    def test_patch_solo_cambia_lo_enviado(self):
        r = self.client.patch(self.url, {'email': 'nueva@example.com'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['full_name'], 'Ana López')

    def test_eliminar_usuario(self):
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    # ---------- Validación y errores ----------

    def test_duplicado_409(self):
        # MySQL compara sin distinguir mayúsculas: ANA_99 también está repetido
        for caso in [{'username': 'ana_99'}, {'username': 'ANA_99'},
                     {'email': 'ana@example.com'}]:
            with self.subTest(caso):
                r = self.client.post('/users/', {**self.nuevo, **caso})
                self.assertEqual(r.status_code, 409)

    def test_duplicado_con_otro_error_400(self):
        r = self.client.post('/users/', {'username': 'ana_99', 'email': 'no-es-un-email'})
        self.assertEqual(r.status_code, 400)

    def test_datos_invalidos_400(self):
        for caso in [{'username': 'ab'}, {'username': 'con espacios'}, {'username': '   '},
                     {'email': 'no-es-un-email'}, {'full_name': '   '}]:
            with self.subTest(caso):
                r = self.client.post('/users/', {**self.nuevo, **caso})
                self.assertEqual(r.status_code, 400)
                self.assertEqual(list(r.json()), list(caso))  # señala el campo erróneo

    def test_cuerpo_que_no_es_json_415(self):
        r = self.client.post('/users/', 'hola', content_type='text/plain')
        self.assertEqual(r.status_code, 415)

    def test_altas_simultaneas_409(self):
        # Simula que otra petición se adelanta después de validar
        with patch.object(User, 'save', side_effect=IntegrityError):
            r = self.client.post('/users/', self.nuevo)
        self.assertEqual(r.status_code, 409)

    def test_base_de_datos_caida_503(self):
        with patch('users.views.UserViewSet.get_queryset', side_effect=OperationalError):
            r = self.client.get('/users/')
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json(), {'detail': 'Error de base de datos'})
