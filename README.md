# Spotify Users API (Django)

API REST desarrollada con **Django** y **Django REST Framework** para gestionar usuarios,
sus preferencias musicales y sus canciones y artistas favoritos, con persistencia en
**MySQL** e integración con la **Web API de Spotify**.

## Tecnologías
- Python 3.10+ (probado con 3.14) · Django 5.2 LTS · Django REST Framework
- MySQL 8 (`mysqlclient`)
- httpx (cliente de Spotify)
- drf-spectacular (documentación Swagger)

## Requisitos previos
- MySQL Server 8.0.11 o superior en ejecución.
- Una app creada en el [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
  (Client ID y Client Secret).
- En Debian/Ubuntu, los paquetes para compilar `mysqlclient`:
  `sudo apt install pkg-config python3-dev default-libmysqlclient-dev build-essential`

## Instalación
```bash
git clone https://github.com/diegolinesp/fbp-u4-api-django.git
cd fbp-u4-api-django
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

1. Crea la base de datos en MySQL:
   ```sql
   CREATE DATABASE spotify_api_django CHARACTER SET utf8mb4;
   ```
2. Rellena `.env`:

   | Variable | Valor |
   |---|---|
   | `SECRET_KEY` | Clave de Django, entre comillas simples (ver comando abajo) |
   | `DEBUG` | `True` en desarrollo |
   | `ALLOWED_HOSTS` | Dominios separados por comas: `localhost,127.0.0.1` |
   | `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Conexión a MySQL. Para conectar por TCP, usa `127.0.0.1` y no `localhost` |
   | `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET` | Credenciales de la app de Spotify |
   | `SPOTIFY_TOKEN_URL`, `SPOTIFY_API_URL`, `SPOTIFY_TIMEOUT` | Ya incluidas en `.env.example` |

   Para generar la `SECRET_KEY`:
   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
3. Crea las tablas:
   ```bash
   python manage.py migrate
   ```

## Ejecución
```bash
python manage.py runserver
```
- Swagger UI: http://127.0.0.1:8000/docs/
- Esquema OpenAPI: http://127.0.0.1:8000/schema/

## Estructura
```
├── config/                      # Configuración del proyecto
│   ├── settings.py              # Ajustes, leídos de .env
│   ├── urls.py                  # Incluye las rutas de cada app
│   ├── views.py                 # Estado de la API y 404 en JSON
│   ├── exceptions.py            # Traduce las excepciones a códigos HTTP
│   └── tests.py
├── users/                       # Usuarios y preferencias
│   ├── models.py                # User, UserGenre
│   ├── serializers.py           # Validación y conversión a JSON
│   ├── pagination.py
│   ├── views.py
│   ├── urls.py
│   ├── migrations/
│   └── tests/
├── music/                       # Spotify y favoritos
│   ├── models.py                # Artist, Track, FavoriteTrack, FavoriteArtist
│   ├── spotify_client.py        # Cliente de la Web API de Spotify
│   ├── exceptions.py            # Errores del cliente de Spotify
│   ├── converters.py            # Formato de los IDs de Spotify en las rutas
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   ├── migrations/
│   └── tests/
├── .env.example
├── manage.py
└── requirements.txt
```

## Endpoints
| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health/` | Estado de la API y de MySQL |
| POST | `/users/` | Crea un usuario |
| GET | `/users/` | Lista usuarios (`limit`, `offset`) |
| GET | `/users/{id}/` | Obtiene un usuario |
| PUT | `/users/{id}/` | Actualiza un usuario (sustitución completa) |
| PATCH | `/users/{id}/` | Actualiza solo los campos enviados |
| DELETE | `/users/{id}/` | Elimina un usuario, sus preferencias y sus favoritos |
| GET | `/users/{id}/preferences/` | Géneros favoritos del usuario |
| PUT | `/users/{id}/preferences/` | Sustituye los géneros favoritos |
| POST | `/users/{id}/favorites/tracks/` | Añade una canción favorita (validada en Spotify) |
| GET | `/users/{id}/favorites/tracks/` | Lista las canciones favoritas |
| DELETE | `/users/{id}/favorites/tracks/{track_id}/` | Quita una canción favorita |
| POST | `/users/{id}/favorites/artists/` | Añade un artista favorito (validado en Spotify) |
| GET | `/users/{id}/favorites/artists/` | Lista los artistas favoritos |
| DELETE | `/users/{id}/favorites/artists/{artist_id}/` | Quita un artista favorito |
| GET | `/spotify/search/tracks/` | Busca canciones en Spotify (`q`, `limit`) |
| GET | `/spotify/search/artists/` | Busca artistas en Spotify (`q`, `limit`) |
| GET | `/spotify/tracks/{track_id}/` | Datos de una canción |
| GET | `/spotify/artists/{artist_id}/` | Datos de un artista |

Ejemplos de cuerpo:
```
POST /users/
{"username": "ana_99", "email": "ana@example.com", "full_name": "Ana López"}

PUT /users/1/preferences/
{"genres": ["rock", "jazz"]}

POST /users/1/favorites/tracks/
{"track_id": "4u7EnebtmKWzUH433cf5Qv"}

POST /users/1/favorites/artists/
{"artist_id": "1dfeR4HaWDbWqFHLkxsg1d"}
```

- Las rutas terminan en `/` y la API solo acepta y devuelve JSON.
- Los favoritos se sirven desde la base de datos. Con `?refresh=true` se actualizan antes
  desde Spotify.
- Las búsquedas admiten un `limit` de 1 a 10, el máximo que permite Spotify.

## Códigos de respuesta
| Código | Significado |
|---|---|
| 200 / 201 / 204 | Éxito / recurso creado / eliminado sin contenido |
| 400 | Datos no válidos |
| 404 | Usuario, favorito o recurso de Spotify no encontrado |
| 409 | Duplicado (username, email o favorito ya existente) |
| 415 | El cuerpo de la petición no es JSON |
| 502 / 504 | Error o timeout al contactar con Spotify |
| 503 | Base de datos no disponible o límite de peticiones de Spotify alcanzado |

## Pruebas
```bash
python manage.py test                # todos los tests
python manage.py test users          # solo una app
```
Django crea una base de datos temporal, así que MySQL debe estar en ejecución y el usuario
necesita permiso para crearla. Las respuestas de Spotify están simuladas: no se usa internet
ni las credenciales. Los tracebacks que aparecen corresponden a los errores simulados.
