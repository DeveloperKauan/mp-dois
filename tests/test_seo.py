import json
import re
import unittest
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree as ET

from app import app
from ofertas import catalogo
from seo import origem_publica


class DescobertaTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_robots_e_sitemap_ja_apontam_para_producao(self):
        r = self.c.get('/robots.txt')
        self.assertIn('Sitemap: https://mp-dois.onrender.com/sitemap.xml', r.text)
        self.assertNotIn('Disallow: /\n', r.text)
        r = self.c.get('/sitemap.xml', headers={'Host': 'preview.example.test'})
        xml = ET.fromstring(r.data)
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        urls = [url.text for url in xml.findall('s:url/s:loc', ns)]
        self.assertEqual(len(urls), len(set(urls)))
        self.assertTrue(all(url.startswith("https://mp-dois.onrender.com/") and not urlsplit(url).query for url in urls))
        self.assertEqual(sum("/ofertas/2026/" in url for url in urls), len(catalogo()))
        principais = {urlsplit(url).path for url in urls if "/ofertas/2026/" not in url}
        self.assertEqual(principais, {
            "/guias", "/biblioteca", "/dados", "/agenda", "/prepara", "/desempenho",
            "/", "/estudar", "/estudar/provas", "/estudar/redacao", "/estudar/vestibulares",
            "/estudar/edital", "/estudar/leituras", "/estudar/apoio", "/provao-2026", "/analises", "/cursos-e-vagas",
            "/analises/30-acertos-em-2025", "/calculadora", "/planejar", "/nota-final", "/sobre",
        })
        for url in [url for url in urls if "/ofertas/2026/" not in url] + [urls[-1]]:
            self.assertEqual(self.c.get(urlsplit(url).path).status_code, 200, url)
        self.assertEqual(self.c.get('/sitemap.xml', headers={'If-None-Match': r.headers['ETag']}).status_code,304)

    def test_urls_estaveis_e_parametros_fora_do_indice(self):
        for rota in ('/cursos-e-vagas', '/analises'):
            r = self.c.get(rota)
            self.assertIn(f'rel="canonical" href="https://mp-dois.onrender.com{rota}"',r.text)
            self.assertNotIn('X-Robots-Tag',r.headers)
        self.assertIn('https://mp-dois.onrender.com/cursos-e-vagas', self.c.get('/analises?aba=ofertas').text)
        r = self.c.get('/analises?acertos=30')
        self.assertIn('X-Robots-Tag',r.headers)
        self.assertNotIn('rel="canonical" href="https://mp-dois.onrender.com/analises?acertos=',r.text)

    def test_estudo_paginas_publicas_distinguem_ano_e_finalidade(self):
        rotas = {
            "/estudar": "Estudar para o Provão Paulista",
            "/estudar/provas": "Provas e gabaritos do Provão Paulista 2025",
            "/estudar/redacao": "Oficina de redação para o Provão Paulista",
            "/estudar/vestibulares": "Provão Paulista, Fuvest ou Enem: qual prova fazer?",
            "/estudar/edital": "Edital e regras do Provão Paulista 2026",
            "/estudar/leituras": "Como entender vagas e chamadas do Provão Paulista",
            "/estudar/apoio": "Onde tirar dúvidas sobre o Provão Paulista",
        }
        titulos, descricoes = set(), set()
        for rota, titulo in rotas.items():
            with self.subTest(rota=rota):
                r = self.c.get(rota)
                self.assertEqual(r.status_code, 200)
                self.assertNotIn("X-Robots-Tag", r.headers)
                self.assertIn(f'rel="canonical" href="https://mp-dois.onrender.com{rota}"', r.text)
                t = re.search(r"<title>([^<]+)</title>", r.text).group(1)
                self.assertTrue(t.startswith(titulo), t)
                titulos.add(t)
                descricoes.add(re.search(r'<meta name="description" content="([^"]+)"', r.text).group(1))
        self.assertEqual(len(titulos), len(rotas))
        self.assertEqual(len(descricoes), len(rotas))

    def test_estudo_indexa_paginas_limpas_nao_variantes(self):
        for rota, query in (
            ("/estudar", "disciplina=matematica"),
            ("/estudar", "edicao=2025"),
            ("/estudar", "mes=2026-11"),
            ("/estudar/provas", "de=revisao&r_disciplina=matematica"),
            ("/estudar/provas", "serie=2"),
        ):
            with self.subTest(rota=rota, query=query):
                r = self.c.get(f"{rota}?{query}")
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.headers["X-Robots-Tag"], "noindex")
                self.assertIn(f'rel="canonical" href="https://mp-dois.onrender.com{rota}"', r.text)
        r = self.c.post("/estudar/provas", data={"serie": "EM-1ª série", "dia1": "30", "dia2": "25"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["X-Robots-Tag"], "noindex")
        self.assertEqual(r.headers["Cache-Control"], "private, no-store")

    def test_chamadas_no_painel_de_cursos(self):
        r = self.c.get("/chamadas-anteriores?oferta=USP+55071%2F4&semestre=1")
        self.assertEqual(r.status_code, 301)
        destino = urlsplit(r.location)
        self.assertEqual(destino.path, "/cursos-e-vagas")
        self.assertEqual(parse_qs(destino.query), {"oferta": ["USP 55071/4"], "semestre": ["1"], "aba": ["chamadas"]})
        painel = self.c.get(r.location)
        self.assertIn('rel="canonical" href="https://mp-dois.onrender.com/cursos-e-vagas"', painel.text)
        self.assertEqual(painel.headers["X-Robots-Tag"], "noindex")
        self.assertIn("4ª chamada", painel.text)
        self.assertIn("grupo indisponível", painel.text)

    def test_aliases_canonicos_mantem_secoes_e_filtros(self):
        casos = {
            "/cartilhas": ("provas", "guias-de-estudo"),
            "/vestibulares": ("vestibulares", "panel-fuvest"),
            "/visualizador_pdf": ("edital", "edicao-2025"),
            "/redacoes": ("redacao", "galeria"),
            "/blog": ("leituras", "leituras"),
            "/links": ("apoio", "apoio"),
        }
        for anterior, (secao, ancora) in casos.items():
            resposta = self.c.get(anterior)
            self.assertEqual(resposta.status_code, 301, anterior)
            destino = urlsplit(resposta.location)
            self.assertEqual(destino.path, f"/estudar/{secao}", anterior)
            self.assertFalse(destino.query)
            # Sem fragmento no Location: o navegador reaproveita o original.
            self.assertFalse(destino.fragment)
            final = self.c.get(resposta.location)
            self.assertEqual(final.status_code, 200)
            self.assertIn(f'id="{ancora}"', final.text)
            self.assertIn(f'rel="canonical" href="https://mp-dois.onrender.com/estudar/{secao}"', final.text)
            self.assertNotIn("X-Robots-Tag", final.headers)
        redacao = self.c.get("/redacoes?vestibular=provao&ano=2025")
        self.assertEqual(parse_qs(urlsplit(redacao.location).query),
                         {"vestibular": ["provao"], "ano": ["2025"]})
        codigo, oferta = next(iter(catalogo().items()))
        correcao = self.c.get("/links?correcao=" + codigo, follow_redirects=True)
        self.assertIn("Corrigir dados de uma oferta", correcao.text)
        self.assertIn(oferta["curso"], correcao.text)
        for parametro in ("regime", "area", "instituicao_minimo", "acertos_iii",
                          "ling_iii", "mat_iii", "hum_iii", "nat_iii", "faixa_simulada"):
            self.assertEqual(self.c.get("/calculadora?" + parametro + "=1").headers["X-Robots-Tag"], "noindex")

    def test_guia_publico_e_resultados_privados(self):
        descricoes = set()
        for rota in ('/', '/guias', '/biblioteca', '/dados', '/agenda', '/prepara', '/desempenho'):
            r = self.c.get(rota)
            self.assertNotIn('noindex', r.headers.get('X-Robots-Tag',''))
            descricoes.add(re.search(r'<meta name="description" content="([^"]+)"', r.text).group(1))
        self.assertEqual(len(descricoes), 7)
        for rota in ('/salvos', '/?curso=6a1ee0bdb1bc744f', '/?uni=USP', '/desempenho?serie=2'):
            self.assertEqual(self.c.get(rota).headers.get('X-Robots-Tag'), 'noindex')
        r = self.c.post('/desempenho', data=dict(serie=1, ano=2026, n=55))
        self.assertEqual(r.headers.get('X-Robots-Tag'), 'noindex')
        self.assertIn('no-store', r.headers['Cache-Control'])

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
