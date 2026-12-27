from django.urls.converters import StringConverter


class SpotifyIdConverter(StringConverter):
    """ID de Spotify: 22 caracteres en base62. Si no lo cumple, la ruta da 404."""

    regex = '[0-9A-Za-z]{22}'
