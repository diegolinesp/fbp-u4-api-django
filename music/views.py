from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from config.exceptions import Conflict
from users.models import User

from . import spotify_client
from .models import Artist, FavoriteArtist, FavoriteTrack, Track
from .serializers import (ArtistSerializer, FavoriteArtistSerializer,
                          FavoritesQuerySerializer, FavoriteTrackSerializer,
                          SearchQuerySerializer, TrackSerializer)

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
    

class FavoriteListView(generics.ListCreateAPIView):
    """Base para listar y añadir favoritos. Las subclases concretan el tipo."""

    model = None  # Track o Artist

    def fetch(self, spotify_id):
        """Pide el elemento a Spotify."""
        raise NotImplementedError

    def save_to_cache(self, data):
        item, _ = self.model.objects.update_or_create(id=data['id'], defaults=data)
        return item

    def get_queryset(self):
        return (self.model.objects
                .filter(favorites__user=self.kwargs['user_id'])
                .annotate(added_at=F('favorites__added_at'))
                .order_by('-added_at'))

    @extend_schema(parameters=[FavoritesQuerySerializer])
    def get(self, request, user_id):
        get_object_or_404(User, pk=user_id)  # 404 y no una lista vacía
        query = FavoritesQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        if query.validated_data['refresh']:
            # Primero se pide todo a Spotify y después se guarda: la transacción es
            # corta y, si Spotify falla, la caché no cambia
            items = [self.fetch(item.id) for item in self.get_queryset()]
            with transaction.atomic():
                for data in items:
                    self.save_to_cache(data)
        return self.list(request)

    def post(self, request, user_id):
        user = get_object_or_404(User, pk=user_id)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Spotify confirma que existe (404 si no) y da los datos para la caché
        data = self.fetch(serializer.validated_data['spotify_id'])
        with transaction.atomic():
            item = self.save_to_cache(data)
            favorite, created = item.favorites.get_or_create(user=user)
        if not created:
            raise Conflict('Ya está en favoritos')
        item.added_at = favorite.added_at
        return Response(self.get_serializer(item).data, status=201)


class FavoriteTracksView(FavoriteListView):
    """Canciones favoritas de un usuario."""

    model = Track
    serializer_class = FavoriteTrackSerializer

    def fetch(self, spotify_id):
        return spotify_client.get_track(spotify_id)


class FavoriteArtistsView(FavoriteListView):
    """Artistas favoritos de un usuario."""

    model = Artist
    serializer_class = FavoriteArtistSerializer

    def fetch(self, spotify_id):
        return spotify_client.get_artist(spotify_id)


class FavoriteDetailView(APIView):
    """Base para quitar favoritos."""

    favorite_model = None  # FavoriteTrack o FavoriteArtist

    @extend_schema(responses={204: None})
    def delete(self, request, user_id, item_id):
        # Solo se borra la relación: la caché puede servir a otros usuarios
        deleted, _ = self.favorite_model.objects.filter(user=user_id, item=item_id).delete()
        if not deleted:
            raise NotFound('No está en los favoritos del usuario')
        return Response(status=204)


class FavoriteTrackDetailView(FavoriteDetailView):
    """Quita una canción de favoritos."""

    favorite_model = FavoriteTrack


class FavoriteArtistDetailView(FavoriteDetailView):
    """Quita un artista de favoritos."""

    favorite_model = FavoriteArtist
