"""Contratos das duas formas de publicar o Prepara."""
import re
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

    def test_projeto_irmao_so_aparece_com_endereco_seguro_e_nao_recebe_a_busca(self):
        cliente = app.test_client()
        for url, aparece in (('https://prepara.example/', True), ('http://prepara.example/', False),
                             ('javascript:void(0)', False), ('', False)):
            for rota in ('/', '/cursos-e-vagas?q=Bauru', '/estudar'):
                with self.subTest(url=url, rota=rota), patch.dict(app.config, PREPARA_URL=url):
                    html = cliente.get(rota).text
                    self.assertEqual('href="https://prepara.example/" target="_blank" rel="noopener noreferrer"' in html, aparece)
                    self.assertNotRegex(html, r'javascript:void|prepara\.example/\?|http://prepara')
                    self.assertIn('href="/prepara"', html)  # o plano da semana é deste site e continua
                    tira = re.findall(r'<a class="tira[^"]*tira-prepara"[^>]*>', html)
                    self.assertEqual(len(tira), 1 if aparece and '?' not in rota else 0)
                    self.assertEqual('mp/irmao.css' in html, bool(tira))  # sem endereço, nem o desenho é baixado
                    self.assertEqual(bool(re.search(r'>[^<]*\bPrepara\b', html)), aparece)
            with self.subTest(url=url, rota='/prepara'), patch.dict(app.config, PREPARA_URL=url):
                self.assertEqual('data-prepara="https://prepara.example/"' in cliente.get('/prepara').text, aparece)
