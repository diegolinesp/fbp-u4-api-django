from rest_framework import viewsets

from .models import User
from .pagination import UserPagination
from .serializers import UserSerializer


class UserViewSet(viewsets.ModelViewSet):
    """CRUD de usuarios."""

    queryset = User.objects.all()
    serializer_class = UserSerializer
    pagination_class = UserPagination