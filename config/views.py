from django.db import connection
from django.http import JsonResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthView(APIView):
    """Comprueba el estado de la API y de MySQL."""

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        # Si MySQL no responde, el manejador de excepciones devuelve un 503
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        return Response({'status': 'ok', 'database': True})


def not_found(request, exception):
    """Respuesta para las rutas que no existen."""
    return JsonResponse({'detail': 'No encontrado.'}, status=404)
