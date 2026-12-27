from unittest.mock import patch

from django.db import OperationalError
from rest_framework.test import APITestCase

from users.models import User, UserGenre


class PreferencesApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create(username='ana_99', email='ana@example.com')
        self.url = f'/users/{self.user.id}/preferences/'

    def test_usuario_sin_preferencias(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {'user_id': self.user.id, 'genres': []})

    def test_put_sustituye_la_lista(self):
        self.client.put(self.url, {'genres': ['rock', 'jazz']})
        r = self.client.put(self.url, {'genres': ['pop']})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get(self.url).json()['genres'], ['pop'])

    def test_put_con_lista_vacia_borra_las_preferencias(self):
        self.client.put(self.url, {'genres': ['rock']})
        r = self.client.put(self.url, {'genres': []})
        self.assertEqual(r.json()['genres'], [])

    def test_normaliza_y_quita_repetidos(self):
        r = self.client.put(self.url, {'genres': ['Rock', ' rock ', 'ROCK', 'Jazz']})
        self.assertEqual(r.json()['genres'], ['jazz', 'rock'])

    def test_generos_que_solo_difieren_en_la_tilde(self):
        r = self.client.put(self.url, {'genres': ['electrónica', 'electronica']})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()['genres']), 2)

    def test_preferencias_invalidas_400(self):
        for caso in [{}, {'genres': 'rock'}, {'genres': ['   ']}, {'genres': ['a' * 51]},
                     {'genres': [f'genero{i}' for i in range(21)]}]:
            with self.subTest(caso):
                self.assertEqual(self.client.put(self.url, caso).status_code, 400)

    def test_usuario_inexistente_404(self):
        url = '/users/0/preferences/'
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.put(url, {'genres': ['rock']}).status_code, 404)

    def test_eliminar_usuario_borra_sus_preferencias(self):
        self.client.put(self.url, {'genres': ['rock']})
        self.client.delete(f'/users/{self.user.id}/')
        self.assertEqual(UserGenre.objects.count(), 0)

    def test_si_falla_el_guardado_se_conserva_la_lista_anterior(self):
        self.client.put(self.url, {'genres': ['rock']})
        with patch.object(UserGenre.objects, 'bulk_create', side_effect=OperationalError):
            r = self.client.put(self.url, {'genres': ['pop']})
        self.assertEqual(r.status_code, 503)
        self.assertEqual(self.client.get(self.url).json()['genres'], ['rock'])
