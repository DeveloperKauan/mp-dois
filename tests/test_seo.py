"""Busca no Google e links compartilhados: o que é público aparece, o que é de alguém não."""
from html import unescape
import json
import re
import unittest
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree as ET

from app import app
from jornada import MATERIAIS_ESTUDO
from ofertas import catalogo
from seo import origem_publica
from vestibulares import CURSOS, INSTITUICOES

SITE = "https://mp-dois.onrender.com"
ENDERECO = "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
CHAMADOS = "/cursos-e-vagas?aba=chamadas"
PAGINAS = {"/", "/calculadora", "/cursos-e-vagas", CHAMADOS, "/agenda", "/analises", "/analises/30-acertos-em-2025",
           "/estudar", "/monitoria", "/novidades", "/prepara", "/sobre",
           "/provao-paulista", "/guia-vestibulares", "/provas-anteriores", "/calculadora/enem-sisu", "/nota-de-corte-provao-paulista"}
PAGINAS.update(f"/estudar/{m}" for m in MATERIAIS_ESTUDO)
PAGINAS.update(f"/cursos-e-vagas/{slug}" for slug in (*INSTITUICOES, *CURSOS))


def meta(html, nome):
    return unescape(re.search(rf'<meta (?:name|property)="{nome}" content="([^"]*)"', html).group(1))


class SeoTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_indexacao_do_sitemap_inteiro(self):
        xml = ET.fromstring(self.c.get("/sitemap.xml").data)
        links, titulos, descricoes = {}, {}, {}
        for loc in xml.iter(ENDERECO):
            rota = loc.text.removeprefix(SITE)
            r = self.c.get(rota)
            self.assertEqual(r.status_code, 200, rota)
            self.assertNotIn("noindex", r.headers.get("X-Robots-Tag", "").lower(), rota)
            self.assertNotIn("noindex", meta(r.text, "robots").lower(), rota)
            titulo = unescape(re.search(r"<title>([^<]+)</title>", r.text).group(1)).strip()
            descricao = meta(r.text, "description").strip()
            for valor, vistos in ((titulo, titulos), (descricao, descricoes)):
                self.assertTrue(valor, rota)
                self.assertNotIn(valor, vistos, (rota, vistos.get(valor)))
                vistos[valor] = rota
            links[rota] = {unescape(a.split("#")[0]) for a in re.findall(r'<a\s[^>]*?href="([^"]+)', r.text)}
            self.assertEqual(re.findall(r'rel="canonical" href="([^"]+)"', r.text), [loc.text], rota)

        # Só links HTML públicos, sem exigir JS ou atravessar resultados filtrados.
        alcance = {"/"}
        for _ in range(2):
            alcance |= {alvo for origem in alcance for alvo in links[origem] if alvo in links}
        self.assertEqual(set(links) - alcance, set())

    def test_consultas_individuais_nao_contaminam_paginas_publicas(self):
        for rota in ("/calculadora?s1_total=30", "/calculadora?s2_mat=4", "/calculadora?s3_modo=total",
                     "/calculadora?meta=70", "/?nota=30", "/salvos?ids=teste", CHAMADOS + "&p1=30"):
            r = self.c.get(rota)
            self.assertEqual(r.headers.get("X-Robots-Tag"), "noindex", rota)
            self.assertTrue(r.cache_control.private and r.cache_control.no_store, rota)
            self.assertEqual(r.headers.get("Referrer-Policy"), "no-referrer", rota)
        for rota in ("/calculadora", CHAMADOS):
            for metodo in (self.c.get, self.c.head):
                r = metodo(rota)
                self.assertEqual(r.status_code, 200, rota)
                self.assertNotIn("X-Robots-Tag", r.headers, rota)
        self.assertEqual(self.c.get("/chamadas-anteriores").location, CHAMADOS)

    def test_falha_temporaria_preserva_privacidade_sem_excluir_pagina_publica(self):
        from werkzeug.exceptions import InternalServerError
        from app import erro_pagina
        for rota in ("/calculadora", CHAMADOS, "/calculadora?nota=30", "/inicio"):
            with app.test_request_context(rota):
                r = app.process_response(erro_pagina(InternalServerError()))
                self.assertEqual(r.status_code, 500)
                self.assertTrue(r.cache_control.no_store)
                self.assertNotIn('rel="canonical"', r.get_data(as_text=True))
                self.assertNotIn('application/ld+json', r.get_data(as_text=True))
                privado = rota in ("/inicio", "/calculadora?nota=30")
                self.assertEqual("noindex" in r.headers.get("X-Robots-Tag", ""), privado)
                self.assertEqual('content="noindex"' in r.get_data(as_text=True), privado)

    def test_segunda_chamada_separa_semestres_e_edicoes(self):
        from analises import chamadas
        pagina = self.c.get(CHAMADOS).text
        for semestre in ("1", "2"):
            total = sum(int(l["convocacoes"]) for l in chamadas()
                        if l["semestre"] == semestre and l["chamada"] == "2")
            self.assertIn(f"{total:,}".replace(",", ".") + " convocações</strong> para o " + semestre, pagina)
        self.assertIn('href="/provao-paulista#resultado"', pagina)
        self.assertNotIn('id="segunda-chamada-2026"', self.c.get(CHAMADOS + "&grupo=A").text)
        self.assertIn(CHAMADOS + "#segunda-chamada-2026", self.c.get("/provao-paulista").text)

    def test_resultado_e_lista_de_espera_no_html_e_no_calendario(self):
        guia = self.c.get("/provao-paulista").text
        self.assertIn('href="/provao-2026?baixar=ingresso.ics"', guia)
        calendario = self.c.get("/provao-2026?baixar=ingresso.ics")
        self.assertEqual(calendario.mimetype, "text/calendar")
        for data in ("2027-01-07", "2027-01-18", "2027-01-26", "2027-02-02", "2027-02-10"):
            self.assertIn(f'datetime="{data}"', guia)
            self.assertIn("DTSTART;VALUE=DATE:" + data.replace("-", ""), calendario.text)
        self.assertIn("14/02/2027", guia)
        for ancora in ("segunda-chamada", "lista-de-espera"):
            self.assertIn(f'href="#{ancora}"', guia)
            self.assertEqual(guia.count(f'id="{ancora}"'), 1)
        self.assertIn('href="/analises#boletim"', guia)

    def test_mapa_do_site_tem_todas_as_paginas_e_todos_os_cursos(self):
        self.assertIn(f"Sitemap: {SITE}/sitemap.xml", self.c.get("/robots.txt").text)
        r = self.c.get("/sitemap.xml", headers={"Host": "previa.example.test"})
        enderecos = [e.text for e in ET.fromstring(r.data).iter(ENDERECO)]
        self.assertEqual(len(enderecos), len(set(enderecos)))
        self.assertEqual(set(enderecos), {SITE + rota for rota in PAGINAS | {f"/ofertas/2026/{c}" for c in catalogo()}})
        self.assertEqual(self.c.get("/sitemap.xml", headers={"If-None-Match": r.headers["ETag"]}).status_code, 304)

    def test_cada_pagina_tem_titulo_descricao_e_endereco_proprios(self):
        titulos, descricoes = set(), set()
        for rota in PAGINAS | {"/ofertas/2026/6a1ee0bdb1bc744f"}:
            r = self.c.get(rota)
            self.assertEqual(r.status_code, 200, rota)
            self.assertNotIn("X-Robots-Tag", r.headers, rota)
            self.assertIn(f'rel="canonical" href="{SITE}{rota}"', r.text)
            titulo = unescape(re.search(r"<title>([^<]+)</title>", r.text).group(1))
            descricao = meta(r.text, "description")
            self.assertRegex(titulo + descricao, "Prov[aã]o", rota)
            self.assertLessEqual(len(descricao), 170, rota)
            titulos.add(titulo)
            descricoes.add(descricao)
        self.assertEqual((len(titulos), len(descricoes)), (len(PAGINAS) + 1,) * 2)

    def test_link_compartilhado_leva_imagem_que_existe(self):
        for rota in ("/", "/cursos-e-vagas", "/ofertas/2026/6a1ee0bdb1bc744f"):
            html = self.c.get(rota).text
            imagem = urlsplit(meta(html, "og:image"))
            self.assertEqual(f"{imagem.scheme}://{imagem.netloc}", SITE)
            with self.c.get(imagem.path) as r:
                self.assertEqual(r.status_code, 200)
                self.assertLess(len(r.data), 300_000)
            self.assertTrue(meta(html, "og:image:alt"))

    def test_endereco_com_escolha_de_alguem_fica_fora_do_google(self):
        for endereco in ("/cursos-e-vagas?q=medicina", CHAMADOS + "&q=medicina", "/calculadora?curso=6a1ee0bdb1bc744f",
                         "/analises?ano=2024&serie=1", "/analises?acertos=30", "/estudar?treino=2", "/estudar?disciplina=matematica",
                         "/estudar/provas?serie=2"):
            r = self.c.get(endereco, follow_redirects=True)
            self.assertEqual(r.headers.get("X-Robots-Tag"), "noindex", endereco)
            self.assertNotIn(f'{SITE}{endereco}"', unescape(r.text))

    def test_enderecos_antigos_do_estudo_chegam_ao_trecho_certo(self):
        for antigo, (pagina, ancora) in {
            "/cartilhas": ("/estudar/provas", "gabarito-2026"), "/visualizador_pdf": ("/estudar/edital", "edicao-2025"),
            "/redacoes": ("/estudar/redacao", "galeria"), "/links": ("/monitoria", "or-projeto"),
        }.items():
            r = self.c.get(antigo)
            self.assertEqual((r.status_code, urlsplit(r.location).path), (301, pagina), antigo)
            # Sem âncora no Location, o navegador reaproveita a do link original.
            self.assertFalse(urlsplit(r.location).fragment)
            self.assertIn(f'id="{ancora}"', self.c.get(r.location).text)
        filtro = urlsplit(self.c.get("/redacoes?vestibular=provao&ano=2025").location)
        self.assertEqual(parse_qs(filtro.query), {"vestibular": ["provao"]})

    def test_dados_estruturados(self):
        for rota, tipo in (("/", "WebSite"), ("/analises/30-acertos-em-2025", "Article")):
            dados = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', self.c.get(rota).text, re.S).group(1))
            self.assertEqual((dados["@type"], dados["inLanguage"]), (tipo, "pt-BR"))

    def test_origem_publica_e_so_o_dominio(self):
        for errada in ("https://usuario:senha@example.org/historico", "http://example.org", "https://example.org/?q=1"):
            with self.assertRaises(ValueError):
                origem_publica(errada)


if __name__ == "__main__":
    unittest.main()
