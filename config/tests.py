from unittest.mock import patch

from django.db import OperationalError
from rest_framework.test import APITestCase


class SystemTests(APITestCase):
    def test_health(self):
        r = self.client.get('/health/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {'status': 'ok', 'database': True})

    def test_health_con_mysql_caido_503(self):
        with patch('config.views.connection') as connection:
            connection.cursor.side_effect = OperationalError
            self.assertEqual(self.client.get('/health/').status_code, 503)
    
    def test_ruta_inexistente_devuelve_json(self):
        r = self.client.get('/no-existe/')
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json(), {'detail': 'No encontrado.'})
        
    def test_el_navegador_tambien_recibe_json(self):
        r = self.client.get('/health/', HTTP_ACCEPT='text/html,*/*;q=0.8')
        self.assertEqual(r.headers['Content-Type'], 'application/json')