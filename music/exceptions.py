class SpotifyError(Exception):
    """Fallo al consultar Spotify: red, credenciales o respuesta inesperada."""


class SpotifyBadRequest(SpotifyError):
    """Spotify considera inválidos los parámetros."""


class SpotifyNotFound(SpotifyError):
    """El recurso no existe en Spotify."""


class SpotifyTimeout(SpotifyError):
    """Spotify no ha respondido a tiempo."""


class SpotifyRateLimit(SpotifyError):
    """Se ha superado el límite de peticiones de Spotify."""

    def __init__(self, message, retry_after):
        super().__init__(message)
        self.retry_after = retry_after  # segundos que hay que esperar
