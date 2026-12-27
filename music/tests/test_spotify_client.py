import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import httpx
from django.core.cache import cache
from django.test import SimpleTestCase

from music import spotify_client
from music.exceptions import (SpotifyBadRequest, SpotifyError, SpotifyNotFound,
                              SpotifyRateLimit, SpotifyTimeout)

TRACK_ID = '4u7EnebtmKWzUH433cf5Qv'
TOKEN = httpx.Response(200, json={'access_token': 'abc', 'expires_in': 3600})
TRACK = httpx.Response(200, json={
    'id': TRACK_ID,
    'name': 'Under Pressure',
    'artists': [{'name': 'Queen'}, {'name': 'David Bowie'}],
    'album': {'name': 'Hot Space'},
    'duration_ms': 248000,
    'external_urls': {'spotify': 'https://open.spotify.com/track/1'},
})


class SpotifyClientTests(SimpleTestCase):
    def setUp(self):
        cache.clear()  # cada test empieza sin token
        patcher = patch('music.spotify_client.httpx.request')
        self.http = patcher.start()
        self.addCleanup(patcher.stop)

    def test_simplifica_la_cancion(self):
        self.http.side_effect = [TOKEN, TRACK]
        self.assertEqual(spotify_client.get_track(TRACK_ID), {
            'id': TRACK_ID,
            'name': 'Under Pressure',
            'artist_names': 'Queen, David Bowie',
            'album_name': 'Hot Space',
            'duration_ms': 248000,
            'spotify_url': 'https://open.spotify.com/track/1',
        })
        self.assertEqual(self.http.call_args.kwargs['headers'],
                         {'Authorization': 'Bearer abc'})

    def test_busqueda_descarta_los_null(self):
        artista = {'id': '1dfeR4HaWDbWqFHLkxsg1d', 'name': 'Queen', 'images': []}
        self.http.side_effect = [
            TOKEN, httpx.Response(200, json={'artists': {'items': [None, artista]}})]
        resultados = spotify_client.search('artist', 'queen', 10)
        self.assertEqual(len(resultados), 1)
        self.assertIsNone(resultados[0]['image_url'])

    # ---------- Token ----------

    def test_reutiliza_el_token(self):
        self.http.side_effect = [TOKEN, TRACK, TRACK]
        spotify_client.get_track(TRACK_ID)
        spotify_client.get_track(TRACK_ID)
        self.assertEqual(self.http.call_count, 3)  # un token y dos canciones

    def test_renueva_el_token_tras_un_401(self):
        self.http.side_effect = [TOKEN, httpx.Response(401), TOKEN, TRACK]
        self.assertEqual(spotify_client.get_track(TRACK_ID)['id'], TRACK_ID)

    def test_peticiones_simultaneas_piden_un_solo_token(self):
        def token_lento(*args, **kwargs):
            time.sleep(0.05)  # da tiempo a que lleguen los demás hilos
            return TOKEN

        self.http.side_effect = token_lento
        with ThreadPoolExecutor(5) as pool:
            tokens = list(pool.map(lambda _: spotify_client._get_token(), range(5)))
        self.assertEqual(tokens, ['abc'] * 5)
        self.assertEqual(self.http.call_count, 1)

    # ---------- Errores ----------

    def test_credenciales_incorrectas(self):
        self.http.side_effect = [httpx.Response(400, json={'error': 'invalid_client'})]
        with self.assertRaisesMessage(SpotifyError, 'Error de autenticación con Spotify'):
            spotify_client.get_track(TRACK_ID)

    def test_traduce_los_errores(self):
        casos = [
            (httpx.Response(400), SpotifyBadRequest),
            (httpx.Response(404), SpotifyNotFound),
            (httpx.Response(429), SpotifyRateLimit),
            (httpx.Response(500), SpotifyError),
            (httpx.ConnectTimeout('timeout'), SpotifyTimeout),
            (httpx.ConnectError('sin red'), SpotifyError),
        ]
        cache.set(spotify_client.TOKEN_KEY, 'abc')
        for respuesta, error in casos:
            with self.subTest(respuesta):
                self.http.side_effect = [respuesta]
                with self.assertRaises(SpotifyError) as cm:
                    spotify_client.get_track(TRACK_ID)
                self.assertIs(type(cm.exception), error)
