from django.core.validators import MinLengthValidator, RegexValidator
from django.db import models


class User(models.Model):
    """Usuario de la API. No hereda de AbstractUser porque no hay login."""

    username = models.CharField(
        max_length=50,
        unique=True,
        validators=[
            MinLengthValidator(3),
            RegexValidator(r'^[a-zA-Z0-9_]+$',
                           'Solo se permiten letras, números y guiones bajos.'),
        ],
    )
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=100, null=True)  # opcional
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users'
        ordering = ['id']

    def __str__(self):
        return self.username


class UserGenre(models.Model):
    """Género musical favorito de un usuario."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='genres')
    # La collation por defecto de MySQL ignora las tildes y trataría 'electrónica'
    # y 'electronica' como el mismo género; la binaria los distingue
    genre = models.CharField(max_length=50, db_collation='utf8mb4_bin')

    class Meta:
        db_table = 'user_genres'
        ordering = ['genre']
        constraints = [
            models.UniqueConstraint(fields=['user', 'genre'], name='unique_user_genre'),
        ]

    def __str__(self):
        return self.genre
