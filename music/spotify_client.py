"""Cliente de la Web API de Spotify.

No depende de Django REST Framework: lanza sus propias excepciones y
config/exceptions.py las traduce a códigos HTTP.
"""
import logging
import threading

import httpx
from django.conf import settings
from django.core.cache import cache

from .exceptions import (SpotifyBadRequest, SpotifyError, SpotifyNotFound,
                         SpotifyRateLimit, SpotifyTimeout)

logger = logging.getLogger(__name__)

TOKEN_KEY = 'spotify_token'
_token_lock = threading.Lock()


def _request(method, url, **kwargs):
    """Hace una petición y traduce los fallos de red a excepciones propias."""
    try:
        return httpx.request(method, url, timeout=settings.SPOTIFY_TIMEOUT, **kwargs)
    # 'from exc' conserva la causa original para que aparezca en el log
    except httpx.TimeoutException as exc:
        raise SpotifyTimeout('Spotify no ha respondido a tiempo') from exc
    except httpx.HTTPError as exc:
        raise SpotifyError('No se pudo contactar con Spotify') from exc


def _request_token():
    """Pide un token con el flujo Client Credentials (sin usuario de Spotify)."""
    r = _request('POST', settings.SPOTIFY_TOKEN_URL,
                 data={'grant_type': 'client_credentials'},
                 auth=(settings.SPOTIFY_CLIENT_ID, settings.SPOTIFY_CLIENT_SECRET))
    if r.status_code != 200:
        # Credenciales mal configuradas: es un fallo del servidor, no del cliente
        logger.error('Spotify rechazó la autenticación: %s %s', r.status_code, r.text)
        raise SpotifyError('Error de autenticación con Spotify')
    data = r.json()
    return data['access_token'], data['expires_in']


def _get_token():
    """Devuelve el token guardado en caché o pide uno nuevo."""
    token = cache.get(TOKEN_KEY)
    if token is None:
        # Si varios hilos llegan a la vez, solo el primero renueva el token
        with _token_lock:
            token = cache.get(TOKEN_KEY)  # otro hilo pudo renovarlo durante la espera
            if token is None:
                token, expires_in = _request_token()
                cache.set(TOKEN_KEY, token, expires_in - 60)  # margen de 60 s
    return token


def _get(path, params=None):
    """GET a la Web API de Spotify."""
    for _ in range(2):
        r = _request('GET', f'{settings.SPOTIFY_API_URL}{path}', params=params,
                     headers={'Authorization': f'Bearer {_get_token()}'})
        if r.status_code != 401:
            break
        # 401 = token caducado o revocado: se descarta y se reintenta una sola vez
        cache.delete(TOKEN_KEY)

    if r.status_code == 200:
        return r.json()
    if r.status_code == 400:
        raise SpotifyBadRequest('Parámetros no válidos para Spotify')
    if r.status_code == 404:
        raise SpotifyNotFound('Recurso no encontrado en Spotify')
    if r.status_code == 429:
        raise SpotifyRateLimit('Límite de peticiones de Spotify alcanzado, inténtalo más tarde',
                               retry_after=r.headers.get('Retry-After', '30'))
    logger.error('Respuesta inesperada de Spotify en %s: %s %s', path, r.status_code, r.text)
    raise SpotifyError(f'Error inesperado de Spotify ({r.status_code})')


# Spotify devuelve objetos muy grandes: nos quedamos solo con lo que guarda la BD
def _simplify_track(track):
    return {
        'id': track['id'],
        'name': track['name'],
        'artist_names': ', '.join(artist['name'] for artist in track['artists']),
        'album_name': track.get('album', {}).get('name'),
        'duration_ms': track['duration_ms'],
        'spotify_url': track.get('external_urls', {}).get('spotify'),
    }


def _simplify_artist(artist):
    images = artist.get('images') or []
    return {
        'id': artist['id'],
        'name': artist['name'],
        'spotify_url': artist.get('external_urls', {}).get('spotify'),
        'image_url': images[0]['url'] if images else None,
    }


def get_track(track_id):
    return _simplify_track(_get(f'/tracks/{track_id}'))


def get_artist(artist_id):
    return _simplify_artist(_get(f'/artists/{artist_id}'))


def search(kind, q, limit):
    """Busca en Spotify; kind es 'track' o 'artist'."""
    data = _get('/search', {'q': q, 'type': kind, 'limit': limit})
    simplify = _simplify_track if kind == 'track' else _simplify_artist
    # Spotify a veces devuelve elementos null en las búsquedas: se descartan
    return [simplify(item) for item in data[f'{kind}s']['items'] if item]
