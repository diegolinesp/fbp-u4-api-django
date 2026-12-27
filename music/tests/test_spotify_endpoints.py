from unittest.mock import patch

from rest_framework.test import APISimpleTestCase

from music.exceptions import (SpotifyBadRequest, SpotifyError, SpotifyNotFound,
                              SpotifyRateLimit, SpotifyTimeout)

TRACK = {'id': '4u7EnebtmKWzUH433cf5Qv', 'name': 'Bohemian Rhapsody',
         'artist_names': 'Queen', 'album_name': 'A Night At The Opera',
         'duration_ms': 354320, 'spotify_url': None}
ARTIST = {'id': '1dfeR4HaWDbWqFHLkxsg1d', 'name': 'Queen',
          'spotify_url': None, 'image_url': None}
TRACK_URL = f'/spotify/tracks/{TRACK["id"]}/'


class SpotifyApiTests(APISimpleTestCase):
    @patch('music.views.spotify_client.search', return_value=[TRACK])
    def test_buscar_canciones(self, search):
        r = self.client.get('/spotify/search/tracks/?q=queen&limit=5')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [TRACK])
        search.assert_called_once_with('track', q='queen', limit=5)

    @patch('music.views.spotify_client.search', return_value=[ARTIST])
    def test_buscar_artistas(self, search):
        r = self.client.get('/spotify/search/artists/?q=queen')
        self.assertEqual(r.json(), [ARTIST])
        search.assert_called_once_with('artist', q='queen', limit=10)

    @patch('music.views.spotify_client.search')
    def test_busqueda_invalida_400(self, search):
        for params in ['', '?q=', '?q=%20%20', '?q=queen&limit=0', '?q=queen&limit=11']:
            with self.subTest(params):
                r = self.client.get(f'/spotify/search/tracks/{params}')
                self.assertEqual(r.status_code, 400)
        search.assert_not_called()

    @patch('music.views.spotify_client.get_track', return_value=TRACK)
    def test_obtener_cancion(self, get_track):
        r = self.client.get(TRACK_URL)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), TRACK)

    @patch('music.views.spotify_client.get_artist', return_value=ARTIST)
    def test_obtener_artista(self, get_artist):
        r = self.client.get(f'/spotify/artists/{ARTIST["id"]}/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), ARTIST)

    @patch('music.views.spotify_client.get_track')
    def test_id_mal_formado_404_sin_llamar_a_spotify(self, get_track):
        self.assertEqual(self.client.get('/spotify/tracks/corto/').status_code, 404)
        get_track.assert_not_called()

    def test_errores_de_spotify(self):
        for error, codigo in [(SpotifyBadRequest, 400), (SpotifyNotFound, 404),
                              (SpotifyError, 502), (SpotifyTimeout, 504)]:
            with (self.subTest(codigo),
                  patch('music.views.spotify_client.get_track', side_effect=error('fallo'))):
                r = self.client.get(TRACK_URL)
                self.assertEqual(r.status_code, codigo)
                self.assertEqual(r.json(), {'detail': 'fallo'})

    def test_limite_de_peticiones_503(self):
        error = SpotifyRateLimit('límite', retry_after='30')
        with patch('music.views.spotify_client.get_track', side_effect=error):
            r = self.client.get(TRACK_URL)
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.headers['Retry-After'], '30')
