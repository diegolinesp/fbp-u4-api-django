from django.urls import path, register_converter

from .converters import SpotifyIdConverter
from .views import (FavoriteArtistDetailView, FavoriteArtistsView,
                    FavoriteTrackDetailView, FavoriteTracksView, SearchArtistsView,
                    SearchTracksView, SpotifyArtistView, SpotifyTrackView)

register_converter(SpotifyIdConverter, 'spotify_id')

urlpatterns = [
    path('spotify/search/tracks/', SearchTracksView.as_view()),
    path('spotify/search/artists/', SearchArtistsView.as_view()),
    path('spotify/tracks/<spotify_id:track_id>/', SpotifyTrackView.as_view()),
    path('spotify/artists/<spotify_id:artist_id>/', SpotifyArtistView.as_view()),
    path('users/<int:user_id>/favorites/tracks/', FavoriteTracksView.as_view()),
    path('users/<int:user_id>/favorites/tracks/<spotify_id:item_id>/',
         FavoriteTrackDetailView.as_view()),
    path('users/<int:user_id>/favorites/artists/', FavoriteArtistsView.as_view()),
    path('users/<int:user_id>/favorites/artists/<spotify_id:item_id>/',
         FavoriteArtistDetailView.as_view()),
]
