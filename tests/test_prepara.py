"""Contratos das duas formas de publicar o Prepara."""
import unittest
from unittest.mock import patch

from app import app
from prepara_site import criar_app


class PreparaTest(unittest.TestCase):
    def test_aplicacao_independente_e_integracao(self):
        site = criar_app().test_client()
        self.assertEqual(site.get('/').location, '/prepara')
        self.assertEqual(site.get('/api/catalogo').status_code, 404)
        for cliente in (site, app.test_client()):
            html = cliente.get('/prepara').text
            self.assertIn('Quanto tempo você tem hoje?', html)
            self.assertIn('/static/prepara/planner.js', html)
            self.assertNotIn('/static/guia.js', html)
            self.assertNotIn('gabarito"', html)
            self.assertNotIn('data-ficha', html)
            with cliente.get('/prepara-sw.js') as worker:
                self.assertIn('javascript', worker.mimetype)
            with cliente.post('/prepara/corrigir', data={'item': 0, 'resposta': 1}) as result:
                self.assertEqual(result.json['correta'], 1)
                self.assertIn('no-store', result.headers['Cache-Control'])

    def test_portal_nao_transfere_busca_nem_notas(self):
        for url, endereco in (('https://prepara.example/', 'https://prepara.example/'),
                              ('javascript:void(0)', '/prepara')):
            with patch.dict(app.config, PREPARA_URL=url):
                html = app.test_client().get('/cursos-e-vagas?q=Bauru').text
                self.assertIn(f'href="{endereco}" target="_blank" rel="noopener noreferrer"', html)
                self.assertNotIn(endereco + '?', html)
