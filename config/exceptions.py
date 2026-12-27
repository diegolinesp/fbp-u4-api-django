import logging

from django.db import DatabaseError, IntegrityError
from django.http import Http404
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

from music.exceptions import (SpotifyBadRequest, SpotifyError, SpotifyNotFound,
                              SpotifyRateLimit, SpotifyTimeout)

logger = logging.getLogger(__name__)

# Código HTTP de cada error de Spotify; los demás son 502 (falla el servicio externo)
SPOTIFY_STATUS = {
    SpotifyBadRequest: 400,
    SpotifyNotFound: 404,
    SpotifyRateLimit: 503,
    SpotifyTimeout: 504,
}


class Conflict(APIException):
    """Error 409: DRF no trae una excepción para los conflictos."""

    status_code = 409
    default_detail = 'Conflicto con datos ya existentes'
    default_code = 'conflict'


def only_duplicates(exc):
    """Indica si todos los errores de validación son de valores repetidos."""
    codes = exc.get_codes()
    return isinstance(codes, dict) and all(c == ['unique'] for c in codes.values())


def api_exception_handler(exc, context):
    """Amplía el manejador de DRF con los conflictos y los errores de base de datos."""
    path = context['request'].path

    if isinstance(exc, Http404):
        exc = NotFound()  # usa el mensaje de DRF, traducido al español

    # IntegrityError hereda de DatabaseError, así que se comprueba antes.
    # Cubre dos peticiones simultáneas con el mismo username: ambas pasan la
    # validación, pero la restricción UNIQUE rechaza la segunda
    if isinstance(exc, IntegrityError):
        logger.warning('Conflicto de integridad en %s: %s', path, exc)
        return Response({'detail': 'Conflicto con datos ya existentes'}, status=409)

    # El detalle queda en el log y el cliente recibe un mensaje genérico
    if isinstance(exc, DatabaseError):
        logger.error('Error de base de datos en %s', path, exc_info=exc)
        return Response({'detail': 'Error de base de datos'}, status=503)

    if isinstance(exc, SpotifyError):
        status = SPOTIFY_STATUS.get(type(exc), 502)
        if status >= 500:
            logger.error('Error de Spotify en %s: %s', path, exc, exc_info=exc)
        headers = None
        if isinstance(exc, SpotifyRateLimit):
            headers = {'Retry-After': exc.retry_after}
        return Response({'detail': str(exc)}, status=status, headers=headers)

    response = exception_handler(exc, context)
    if isinstance(exc, ValidationError) and only_duplicates(exc):
        response.status_code = 409
    return response
