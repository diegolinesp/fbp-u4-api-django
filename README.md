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
├── config/                  # Ajustes, rutas principales y estado de la API
│   └── exceptions.py        # Traduce las excepciones a códigos HTTP
├── users/                   # Usuarios y preferencias
│   └── tests/
├── music/                   # Spotify y favoritos
│   ├── spotify_client.py    # Cliente de la Web API de Spotify
│   ├── exceptions.py        # Errores del cliente de Spotify
│   ├── converters.py        # Formato de los IDs de Spotify en las rutas
│   └── tests/
├── .env.example
├── manage.py
└── requirements.txt
```
Cada app tiene sus propios modelos, serializers, vistas, rutas y migraciones.

## Endpoints
`{tipo}` puede ser `tracks` (canciones) o `artists` (artistas).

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
| GET | `/users/{id}/favorites/{tipo}/` | Lista los favoritos (`refresh=true` los actualiza desde Spotify) |
| POST | `/users/{id}/favorites/{tipo}/` | Añade un favorito (validado en Spotify) |
| DELETE | `/users/{id}/favorites/{tipo}/{spotify_id}/` | Quita un favorito |
| GET | `/spotify/search/{tipo}/` | Busca en Spotify (`q`, `limit` de 1 a 10) |
| GET | `/spotify/{tipo}/{spotify_id}/` | Datos de una canción o un artista |

Las rutas terminan en `/` y la API solo acepta y devuelve JSON. El cuerpo de cada petición
se puede consultar y probar en Swagger (`/docs/`).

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
python manage.py test
```
Usan una base de datos temporal, así que MySQL debe estar en ejecución y el usuario necesita
permiso para crearla. Las respuestas de Spotify están simuladas. Los tracebacks que aparecen
son de los errores simulados.
