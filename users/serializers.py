from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'full_name', 'created_at', 'updated_at']
        # PUT sustituye el usuario completo: si falta full_name, pasa a ser null.
        # Sin este default, DRF conservaría el valor anterior
        extra_kwargs = {'full_name': {'default': None}}


class PreferencesSerializer(serializers.Serializer):
    user_id = serializers.IntegerField(read_only=True)
    genres = serializers.ListField(child=serializers.CharField(max_length=50),
                                   max_length=20)

    def validate_genres(self, value):
        # 'Rock', ' rock' y 'ROCK' cuentan como el mismo género (CharField ya quita
        # los espacios). dict.fromkeys elimina los repetidos
        return list(dict.fromkeys(genre.lower() for genre in value))
