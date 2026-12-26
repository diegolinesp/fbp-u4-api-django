from django.db import transaction
from rest_framework import generics, viewsets
from rest_framework.response import Response

from .models import User, UserGenre
from .pagination import UserPagination
from .serializers import PreferencesSerializer, UserSerializer


class UserViewSet(viewsets.ModelViewSet):
    """CRUD de usuarios."""

    queryset = User.objects.all()
    serializer_class = UserSerializer
    pagination_class = UserPagination


class PreferencesView(generics.GenericAPIView):
    """Géneros favoritos de un usuario."""

    queryset = User.objects.all()
    serializer_class = PreferencesSerializer
    lookup_url_kwarg = 'user_id'

    def get(self, request, user_id):
        return self.build_response(self.get_object())  # 404 si el usuario no existe

    def put(self, request, user_id):
        user = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # PUT sustituye la lista completa. Al ir en una transacción, si falla el
        # guardado se conserva la lista anterior
        with transaction.atomic():
            user.genres.all().delete()
            UserGenre.objects.bulk_create(
                UserGenre(user=user, genre=genre)
                for genre in serializer.validated_data['genres']
            )
        return self.build_response(user)

    def build_response(self, user):
        genres = list(user.genres.values_list('genre', flat=True))
        return Response(self.get_serializer({'user_id': user.id, 'genres': genres}).data)
