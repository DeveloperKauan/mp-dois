"""Verifica os destinos internos renderizados, sem rede ou dados pessoais."""
from collections import Counter
from functools import lru_cache
from html.parser import HTMLParser
from unittest import TestCase
from urllib.parse import unquote, urljoin, urlsplit

from app import app


class IndiceHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        valores = dict(attrs)
        if valores.get("id"):
            self.ids[valores["id"]] += 1
        if tag == "a" and valores.get("href"):
            self.links.add(valores["href"])

    handle_startendtag = handle_starttag


class DestinosPublicosTest(TestCase):
    def test_links_e_ancoras_renderizados(self):
        cliente = app.test_client()
        origem = "https://mp-dois.onrender.com"
        rotas = (
            "/", "/inicio", "/simular", "/simular?modo=meta", "/guias", "/dados", "/prepara", "/desempenho", "/salvos", "/agenda", "/biblioteca", "/sobre", "/provao-2026", "/planejar", "/calculadora", "/nota-final",
            "/estudar", "/estudar/provas", "/estudar/redacao", "/estudar/vestibulares",
            "/estudar/edital", "/estudar/leituras", "/estudar/apoio", "/formulario",
            "/analises", "/analises/30-acertos-em-2025", "/cursos-e-vagas",
            "/cursos-e-vagas?q=Medicina+Bauru", "/cursos-e-vagas?q=SEMRESULTADO",
            "/cursos-e-vagas?aba=chamadas",
            "/cursos-e-vagas?aba=chamadas&oferta=USP+55071%2F4",
            "/cursos-e-vagas?aba=chamadas&oferta=SEMRESULTADO",
            "/ofertas/2026/6a1ee0bdb1bc744f", "/rota-inexistente",
        )

        @lru_cache(maxsize=None)
        def carregar(rota):
            indice = IndiceHTML()
            requisitar = cliente.head if rota.startswith("/static/") else cliente.get
            with requisitar(rota, follow_redirects=True) as resultado:
                if resultado.mimetype == "text/html" and not rota.startswith("/static/"):
                    indice.feed(resultado.text)
                return resultado.status_code, indice

        falhas = []
        for rota in rotas:
            _, indice = carregar(rota)
            for id_, n in indice.ids.items():
                if n > 1:
                    falhas.append(f"{rota}: id duplicado {id_}")
            for href in sorted(indice.links):
                destino = urlsplit(urljoin(origem + rota, href))
                if destino.scheme != "https" or destino.netloc != urlsplit(origem).netloc:
                    continue
                rota_destino = destino.path + ("?" + destino.query if destino.query else "")
                status, doc = carregar(rota_destino)
                if status != 200 and rota != rota_destino:
                    falhas.append(f"{rota} → {href}: HTTP {status}")
                elif destino.fragment and not rota_destino.startswith("/static/") and unquote(destino.fragment) not in doc.ids:
                    falhas.append(f"{rota} → {href}: âncora não encontrada")
        self.assertFalse(falhas, "\n" + "\n".join(falhas))
