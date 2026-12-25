from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'full_name', 'created_at', 'updated_at']
        # PUT sustituye el usuario completo: si falta full_name, pasa a ser null.
        # Sin este default, DRF conservaría el valor anterior
        extra_kwargs = {'full_name': {'default': None}}