from unittest.mock import patch

from rest_framework.test import APITestCase

from music.exceptions import SpotifyNotFound, SpotifyTimeout
from music.models import FavoriteTrack, Track
from users.models import User

TRACK_ID = '4u7EnebtmKWzUH433cf5Qv'
OTHER_ID = TRACK_ID.swapcase()  # solo cambian mayúsculas y minúsculas
TRACK = {'id': TRACK_ID, 'name': 'Bohemian Rhapsody', 'artist_names': 'Queen',
         'album_name': 'A Night At The Opera', 'duration_ms': 354320,
         'spotify_url': None}
ARTIST = {'id': '1dfeR4HaWDbWqFHLkxsg1d', 'name': 'Queen',
          'spotify_url': None, 'image_url': None}


class FavoriteTracksApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create(username='ana_99', email='ana@example.com')
        self.url = f'/users/{self.user.id}/favorites/tracks/'
        # Spotify simulado: devuelve la canción con el ID que se le pide
        patcher = patch('music.views.spotify_client.get_track',
                        side_effect=lambda spotify_id: {**TRACK, 'id': spotify_id})
        self.get_track = patcher.start()
        self.addCleanup(patcher.stop)

    def add(self, track_id=TRACK_ID):
        return self.client.post(self.url, {'track_id': track_id})

    # ---------- Añadir ----------

    def test_anadir_favorito(self):
        r = self.add()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json(), {**TRACK, 'added_at': r.json()['added_at']})
        self.assertTrue(Track.objects.filter(id=TRACK_ID).exists())

    def test_favorito_repetido_409(self):
        self.add()
        r = self.add()
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json(), {'detail': 'Ya está en favoritos'})

    def test_ids_que_solo_difieren_en_mayusculas(self):
        self.assertEqual(self.add(TRACK_ID).status_code, 201)
        self.assertEqual(self.add(OTHER_ID).status_code, 201)
        self.assertEqual(Track.objects.count(), 2)

    def test_id_invalido_400_sin_llamar_a_spotify(self):
        for caso in [{}, {'track_id': 'corto'}, {'track_id': '!' * 22}]:
            with self.subTest(caso):
                r = self.client.post(self.url, caso)
                self.assertEqual(r.status_code, 400)
                self.assertEqual(list(r.json()), ['track_id'])
        self.get_track.assert_not_called()

    def test_cancion_que_no_existe_en_spotify_404(self):
        self.get_track.side_effect = SpotifyNotFound('Recurso no encontrado en Spotify')
        self.assertEqual(self.add().status_code, 404)
        self.assertEqual(Track.objects.count(), 0)

    def test_usuario_inexistente_404(self):
        url = '/users/0/favorites/tracks/'
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {'track_id': TRACK_ID}).status_code, 404)

    # ---------- Listar ----------

    def test_listar_desde_la_cache_los_mas_recientes_primero(self):
        self.add(TRACK_ID)
        self.add(OTHER_ID)
        self.get_track.reset_mock()
        r = self.client.get(self.url)
        self.assertEqual([track['id'] for track in r.json()], [OTHER_ID, TRACK_ID])
        self.get_track.assert_not_called()

    def test_cada_usuario_ve_solo_sus_favoritos(self):
        self.add()
        otro = User.objects.create(username='luis', email='luis@example.com')
        otra_url = f'/users/{otro.id}/favorites/tracks/'
        self.assertEqual(self.client.get(otra_url).json(), [])
        self.client.post(otra_url, {'track_id': TRACK_ID})
        self.assertEqual(len(self.client.get(self.url).json()), 1)

    def test_refresh_actualiza_la_cache(self):
        self.add()
        self.get_track.side_effect = [{**TRACK, 'name': 'Nuevo nombre'}]
        r = self.client.get(self.url)
        self.assertEqual(r.json()[0]['name'], 'Bohemian Rhapsody')
        r = self.client.get(f'{self.url}?refresh=true')
        self.assertEqual(r.json()[0]['name'], 'Nuevo nombre')

    def test_si_spotify_falla_en_el_refresh_la_cache_no_cambia(self):
        self.add(TRACK_ID)
        self.add(OTHER_ID)
        # La primera canción responde bien y la segunda no
        self.get_track.side_effect = [{**TRACK, 'id': OTHER_ID, 'name': 'Nuevo nombre'},
                                      SpotifyTimeout('Spotify no ha respondido a tiempo')]
        r = self.client.get(f'{self.url}?refresh=true')
        self.assertEqual(r.status_code, 504)
        self.assertFalse(Track.objects.filter(name='Nuevo nombre').exists())

    # ---------- Quitar ----------

    def test_quitar_favorito_conserva_la_cache(self):
        self.add()
        url = f'{self.url}{TRACK_ID}/'
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertTrue(Track.objects.filter(id=TRACK_ID).exists())

    def test_eliminar_usuario_borra_sus_favoritos_pero_no_la_cache(self):
        self.add()
        self.client.delete(f'/users/{self.user.id}/')
        self.assertEqual(FavoriteTrack.objects.count(), 0)
        self.assertEqual(Track.objects.count(), 1)


class FavoriteArtistsApiTests(APITestCase):
    @patch('music.views.spotify_client.get_artist', return_value=ARTIST)
    def test_anadir_listar_y_quitar(self, get_artist):
        user = User.objects.create(username='ana_99', email='ana@example.com')
        url = f'/users/{user.id}/favorites/artists/'
        r = self.client.post(url, {'artist_id': ARTIST['id']})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.client.get(url).json(), [r.json()])
        self.assertEqual(self.client.delete(f'{url}{ARTIST["id"]}/').status_code, 204)
        self.assertEqual(self.client.get(url).json(), [])
