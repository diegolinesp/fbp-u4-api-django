from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from . import spotify_client
from .serializers import ArtistSerializer, SearchQuerySerializer, TrackSerializer


def search(request, kind, serializer_class):
    """Valida los parámetros de la URL y devuelve los resultados de Spotify."""
    query = SearchQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    results = spotify_client.search(kind, **query.validated_data)
    return Response(serializer_class(results, many=True).data)


class SearchTracksView(APIView):
    """Busca canciones en Spotify."""

    @extend_schema(parameters=[SearchQuerySerializer], responses=TrackSerializer(many=True))
    def get(self, request):
        return search(request, 'track', TrackSerializer)


class SearchArtistsView(APIView):
    """Busca artistas en Spotify."""

    @extend_schema(parameters=[SearchQuerySerializer], responses=ArtistSerializer(many=True))
    def get(self, request):
        return search(request, 'artist', ArtistSerializer)


class SpotifyTrackView(APIView):
    """Obtiene una canción de Spotify."""

    @extend_schema(responses=TrackSerializer)
    def get(self, request, track_id):
        return Response(TrackSerializer(spotify_client.get_track(track_id)).data)


class SpotifyArtistView(APIView):
    """Obtiene un artista de Spotify."""

    @extend_schema(responses=ArtistSerializer)
    def get(self, request, artist_id):
        return Response(ArtistSerializer(spotify_client.get_artist(artist_id)).data)