from django.db import models
from users.models import User


class Artist(models.Model):
    """Caché local de un artista de Spotify."""

    # Los IDs de Spotify distinguen mayúsculas y la collation por defecto de MySQL no:
    # sin la binaria, dos IDs distintos podrían chocar en la clave primaria
    id = models.CharField(max_length=22, primary_key=True, db_collation='utf8mb4_bin')
    name = models.CharField(max_length=500)
    spotify_url = models.URLField(max_length=255, null=True)
    image_url = models.URLField(max_length=500, null=True)
    cached_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'artists'

    def __str__(self):
        return self.name


class Track(models.Model):
    """Caché local de una canción de Spotify."""

    id = models.CharField(max_length=22, primary_key=True, db_collation='utf8mb4_bin')
    name = models.CharField(max_length=500)
    artist_names = models.TextField()  # artistas separados por comas
    album_name = models.CharField(max_length=500, null=True)
    duration_ms = models.PositiveIntegerField()
    spotify_url = models.URLField(max_length=255, null=True)
    cached_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tracks'

    def __str__(self):
        return self.name
    

class Favorite(models.Model):
    """Campos comunes de los favoritos. Al ser abstracto, no crea ninguna tabla."""

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        constraints = [
            models.UniqueConstraint(fields=['user', 'item'], name='unique_%(class)s'),
        ]

    def __str__(self):
        return f'{self.user} - {self.item}'


class FavoriteTrack(Favorite):
    """Canción favorita de un usuario."""

    # PROTECT impide borrar de la caché una canción que alguien tiene en favoritos
    item = models.ForeignKey(Track, on_delete=models.PROTECT, related_name='favorites',
                             db_column='track_id')

    class Meta(Favorite.Meta):
        db_table = 'user_favorite_tracks'


class FavoriteArtist(Favorite):
    """Artista favorito de un usuario."""

    item = models.ForeignKey(Artist, on_delete=models.PROTECT, related_name='favorites',
                             db_column='artist_id')

    class Meta(Favorite.Meta):
        db_table = 'user_favorite_artists'
