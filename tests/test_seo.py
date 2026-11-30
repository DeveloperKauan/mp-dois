import json
import re
import unittest
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from app import app
from ofertas import catalogo
from seo import origem_publica


class DescobertaTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_robots_e_sitemap_ja_apontam_para_producao(self):
        r = self.c.get('/robots.txt')
        self.assertIn('Sitemap: https://provao.onrender.com/sitemap.xml', r.text)
        self.assertNotIn('Disallow: /\n', r.text)
        r = self.c.get('/sitemap.xml', headers={'Host': 'preview.example.test'})
        xml = ET.fromstring(r.data)
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        urls = [url.text for url in xml.findall('s:url/s:loc', ns)]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertTrue(all(url.startswith("https://provao.onrender.com/") and not urlsplit(url).query for url in urls))
        self.assertEqual(sum("/ofertas/2026/" in url for url in urls), len(catalogo()))
        for url in [url for url in urls if "/ofertas/2026/" not in url] + [urls[-1]]:
            self.assertEqual(self.c.get(urlsplit(url).path).status_code, 200, url)
        self.assertEqual(self.c.get('/sitemap.xml', headers={'If-None-Match': r.headers['ETag']}).status_code,304)

    def test_urls_estaveis_e_parametros_fora_do_indice(self):
        for rota in ('/cursos-e-vagas', '/chamadas-anteriores', '/analises'):
            r = self.c.get(rota)
            self.assertIn(f'rel="canonical" href="https://provao.onrender.com{rota}"',r.text)
            self.assertNotIn('X-Robots-Tag',r.headers)
        self.assertIn('https://provao.onrender.com/cursos-e-vagas', self.c.get('/analises?aba=ofertas').text)
        r = self.c.get('/analises?acertos=30')
        self.assertIn('X-Robots-Tag',r.headers)
        self.assertNotIn('rel="canonical" href="https://provao.onrender.com/analises?acertos=',r.text)

    def test_metadados_sao_legiveis(self):
        for rota, tipo in [('/', 'WebSite'), ('/analises/30-acertos-em-2025','Article')]:
            html = self.c.get(rota).text
            dados = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html).group(1))
            self.assertEqual(dados['@type'],tipo)
            self.assertEqual(dados['inLanguage'],'pt-BR')
            self.assertIn('og:description',html)
        calendario = self.c.get('/provao-2026').text
        self.assertIn('Com meus acertos, dá para saber se eu passei?', calendario)
        self.assertIn('https://provaopaulistaseriado.vunesp.com.br/aluno', calendario)
        with self.assertRaises(ValueError):
            origem_publica("https://usuario:senha@example.org/historico")
