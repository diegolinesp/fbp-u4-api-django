from django.db import models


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