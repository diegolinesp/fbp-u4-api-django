from rest_framework import serializers

from .converters import SpotifyIdConverter
from .models import Artist, Track


# El mismo formato que se exige en las rutas
SPOTIFY_ID_PATTERN = f'^{SpotifyIdConverter.regex}$'


class TrackSerializer(serializers.ModelSerializer):
    class Meta:
        model = Track
        fields = ['id', 'name', 'artist_names', 'album_name', 'duration_ms', 'spotify_url']


class ArtistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Artist
        fields = ['id', 'name', 'spotify_url', 'image_url']


class SearchQuerySerializer(serializers.Serializer):
    """Parámetros de búsqueda de la URL."""

    q = serializers.CharField(max_length=100)
    # Spotify redujo el máximo de 50 a 10 en febrero de 2026
    limit = serializers.IntegerField(min_value=1, max_value=10, default=10)


class FavoriteTrackSerializer(TrackSerializer):
    """Recibe solo track_id y devuelve la canción con la fecha en que se añadió."""

    track_id = serializers.RegexField(SPOTIFY_ID_PATTERN, source='spotify_id',
                                      write_only=True)
    added_at = serializers.DateTimeField(read_only=True)

    class Meta(TrackSerializer.Meta):
        fields = ['track_id', *TrackSerializer.Meta.fields, 'added_at']
        read_only_fields = TrackSerializer.Meta.fields


class FavoriteArtistSerializer(ArtistSerializer):
    """Recibe solo artist_id y devuelve el artista con la fecha en que se añadió."""

    artist_id = serializers.RegexField(SPOTIFY_ID_PATTERN, source='spotify_id',
                                       write_only=True)
    added_at = serializers.DateTimeField(read_only=True)

    class Meta(ArtistSerializer.Meta):
        fields = ['artist_id', *ArtistSerializer.Meta.fields, 'added_at']
        read_only_fields = ArtistSerializer.Meta.fields


class FavoritesQuerySerializer(serializers.Serializer):
    """Parámetros de la URL al listar favoritos."""

    refresh = serializers.BooleanField(
        default=False, help_text='Actualiza los datos desde Spotify antes de devolverlos')
