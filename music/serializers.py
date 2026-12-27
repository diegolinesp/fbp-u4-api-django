from rest_framework import serializers

from .models import Artist, Track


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