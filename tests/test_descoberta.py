"""Descoberta por curso, resumos públicos, fontes e limites da indexação."""
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
import json
import re
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from flask import Flask

from app import app
import disputa
import novidades
from seo import configurar_seo
from tempo import BRASILIA
from vestibulares import CURSOS, INSTITUICOES, comparativo

SITE = "https://mp-dois.onrender.com"


def dados(pagina):
    return [json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', pagina, re.S)]


class DescobertaTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_todas_as_ofertas_tem_caminho_direto_sem_filtro_nem_javascript(self):
        capa = self.c.get("/").text
        vistas = []
        for slug, (sigla, *_) in INSTITUICOES.items():
            url = f"/cursos-e-vagas/{slug}"
            self.assertIn(f'href="{url}"', capa)
            ficha = self.c.get(url)
            self.assertEqual(ficha.status_code, 200)
            ids = re.findall(r'href="/ofertas/2026/([a-f0-9]+)"', ficha.text)
            self.assertTrue(all(disputa.cursos()[k]["escola"] == sigla for k in ids))
            vistas.extend(ids)
        self.assertCountEqual(vistas, list(disputa.cursos()))

    def test_comparativos_preservam_os_campi_e_as_formacoes(self):
        for slug in CURSOS:
            painel = comparativo(slug)
            ofertas = painel["ofertas"]
            pagina = self.c.get(f"/cursos-e-vagas/{slug}").text
            self.assertGreater(len(painel["cidades"]), 1)
            self.assertEqual(painel["vagas"], sum(o["vagas"] for o in ofertas))
            self.assertEqual(re.findall(r'href="/ofertas/2026/([a-f0-9]+)"', pagina), [o["id"] for o in reversed(ofertas)])
        self.assertEqual({o["nome"] for o in comparativo("medicina")["ofertas"]}, {"Medicina"})
        self.assertIn("UNICAMP", {o["escola"] for o in comparativo("ads")["ofertas"]})
        self.assertEqual(self.c.get("/cursos-e-vagas/nao-cadastrado").status_code, 404)

    def test_separa_corte_de_procura(self):
        html = self.c.get("/nota-de-corte-provao-paulista").text
        self.assertIn("702 ÷ 9 = 78 por vaga", html)
        self.assertIn("11 convocações", html)
        self.assertIn("22<small> / 90", html)
        ficha = self.c.get("/ofertas/2026/6a1ee0bdb1bc744f").text
        self.assertIn("78 por vaga | Provão 2026", ficha)
        self.assertIn('/cursos-e-vagas/medicina', ficha)
        self.assertEqual({d["@type"] for d in dados(ficha)}, {"WebPage", "BreadcrumbList"})

    def test_fontes_e_dados_estruturados(self):
        artigo, conjunto = dados(self.c.get("/analises/30-acertos-em-2025").text)
        self.assertEqual(artigo["about"]["@id"], conjunto["@id"])
        self.assertEqual(conjunto["@type"], "Dataset")
        csv = conjunto["distribution"]["contentUrl"]
        self.assertTrue(csv.startswith(SITE + "/"))
        self.assertEqual(self.c.get(csv[len(SITE):]).mimetype, "text/csv")
        html = self.c.get("/calculadora/enem-sisu").text
        pagina, = dados(html)
        self.assertEqual(pagina["mainEntity"]["@type"], "WebApplication")
        self.assertIn(pagina["dateModified"], html)
        self.assertIn('href="https://mecnormas.mec.gov.br/', html)
        self.assertIn("4.450 ÷ 6 = 741,67", html)

    def test_paginas_pessoais_e_consultas_nao_recebem_marcacao(self):
        for url in ("/inicio", "/cursos-e-vagas?ate=30", "/cursos-e-vagas/mapa.json", "/formulario",
                    "/ofertas/2026/6a1ee0bdb1bc744f/vaga", "/novidades?vestibular=usp", "/calculadora/enem-sisu?nota=700"):
            r = self.c.get(url)
            self.assertEqual(r.status_code, 200, url)
            self.assertEqual(r.headers.get("X-Robots-Tag"), "noindex", url)
            self.assertFalse(dados(r.text))
        self.assertEqual(self.c.post("/api/catalogo", data={"q": "curso"}).headers["X-Robots-Tag"], "noindex")
        self.assertNotIn("X-Robots-Tag", self.c.get("/?utm_source=escola").headers)

    def test_rss_usa_as_mesmas_noticias_publicadas_e_ancoras_da_pagina(self):
        agora = datetime(2026, 12, 15, 12, tzinfo=BRASILIA)
        def noticia(nome, dias):
            return novidades.Novidade(nome, agora.date() + timedelta(days=dias), "usp", nome, "Resumo", "Fuvest",
                                      "https://www.fuvest.br/")

        anuncios = [noticia("aberta", 0), noticia("agendada", 1), noticia("anterior", -2)]
        with patch("novidades.todas", return_value=anuncios), patch("edicao.relogio_brasilia", return_value=agora):
            r = self.c.get("/novidades.xml", headers={"Host": "exemplo.test"})
            texto = self.c.get("/novidades").text
            itens = ET.fromstring(r.data).findall("./channel/item")
            self.assertEqual([i.findtext("title") for i in itens], ["aberta", "anterior"])
            self.assertEqual([i.findtext("title") for i in itens], [n.titulo for n in novidades.visiveis(agora)[:30]])
            for item in itens:
                link = item.findtext("link")
                self.assertEqual(link, item.findtext("guid"))
                self.assertTrue(link.startswith(SITE + "/novidades#"))
                self.assertIn(f'id="{link.split("#")[1]}"', texto)
                self.assertLessEqual(parsedate_to_datetime(item.findtext("pubDate")), agora)
            self.assertEqual(self.c.get("/novidades.xml", headers={"If-None-Match": r.headers["ETag"]}).status_code, 304)

    def test_indice_para_leitura_so_indica_paginas_publicas(self):
        r = self.c.get("/llms.txt")
        links = re.findall(r'\]\((https://[^)]+)\)', r.text)
        urls = {n.text for n in ET.fromstring(self.c.get("/sitemap.xml").data).findall(".//{*}loc")}
        self.assertIn(SITE + "/calculadora/enem-sisu", links)
        self.assertTrue(set(links) <= urls)
        self.assertEqual(len(links), len(set(links)))
        self.assertNotIn("/api/", r.text)

    def test_previa_nao_anuncia_paginas_publicas(self):
        previa = Flask("previa")
        previa.add_url_rule("/novidades", endpoint="novidades", view_func=lambda: "")
        configurar_seo(previa, "https://previa.example.org", indexavel=False)
        cliente = previa.test_client()
        self.assertNotIn("Sitemap:", cliente.get("/robots.txt").text)
        for url in ("/sitemap.xml", "/llms.txt", "/novidades.xml"):
            r = cliente.get(url)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.headers["X-Robots-Tag"], "noindex")
            self.assertNotIn("mp-dois.onrender.com", r.text)
            self.assertNotIn("<loc>", r.text)
            self.assertNotIn("<item>", r.text)
