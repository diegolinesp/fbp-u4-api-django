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