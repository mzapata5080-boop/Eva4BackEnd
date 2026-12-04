from django.test import TestCase
from django.urls import reverse


class CoreTests(TestCase):
    def test_cliente_api_pagina_renderiza_consumo_endpoints(self):
        resp = self.client.get(reverse('core:cliente_api'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, '/api/token/')
        self.assertContains(resp, '/api/torneos/')
        self.assertContains(resp, '/api/franquicias/')
