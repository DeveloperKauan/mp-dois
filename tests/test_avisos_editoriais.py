"""Contrato do componente editorial nas duas portas de entrada, sem navegador/rede."""
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from html.parser import HTMLParser
from unittest.mock import patch

from app import app
from avisos_home import avisos_ativos


class Painel(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.aberto = False
        self.secoes = 0
        self.artigos = []
        self.categorias = []
        self.atalhos = 0
        self.link_agenda = 0
        self.css = 0
        self.atual = None
        self.campo = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("href") == "/static/avisos.css":
            self.css += 1
        if tag == "a" and a.get("href") == "#avisos":
            self.atalhos += 1
        if tag == "section" and a.get("id") == "avisos":
            self.secoes += 1
            self.aberto = True
            assert a.get("aria-labelledby") == "titulo-avisos"
            assert a.get("tabindex") == "-1"
        if not self.aberto:
            return
        if tag == "h3":
            self.categorias.append("")
            self.campo = "categoria"
        if tag == "article":
            assert self.atual is None
            self.atual = {"titulo": "", "texto": "", "acao": "", "url": "", "id": "", "descrita": ""}
        if tag == "a" and a.get("href") == "/agenda#avisos":
            self.link_agenda += 1
        if self.atual is None:
            return
        if tag == "h4":
            self.campo = "titulo"
            self.atual["id"] = a["id"]
        elif tag == "p":
            self.campo = "texto"
        elif tag == "a":
            assert not self.atual["url"], "Mais de uma acao no mesmo aviso"
            self.campo = "acao"
            self.atual["url"] = a["href"]
            self.atual["descrita"] = a["aria-describedby"]

    def handle_data(self, data):
        if not self.aberto:
            return
        if self.campo == "categoria":
            self.categorias[-1] += data
        elif self.atual is not None and self.campo:
            self.atual[self.campo] += data

    def handle_endtag(self, tag):
        if not self.aberto:
            return
        if tag in ("h3", "h4", "p", "a"):
            self.campo = None
        elif tag == "article":
            self.artigos.append({k: v.strip() for k, v in self.atual.items()})
            self.atual = None
        elif tag == "section":
            self.aberto = False


class AvisosEditoriaisTest(unittest.TestCase):
    def render(self, url, avisos):
        with patch("app.avisos_ativos", return_value=avisos), patch("guia.avisos_ativos", return_value=avisos):
            resposta = app.test_client().get(url)
        self.assertEqual(resposta.status_code, 200)
        parser = Painel()
        parser.feed(resposta.text)
        return parser, resposta.text

    def test_mesmos_avisos_textos_links_e_janelas_nas_duas_rotas(self):
        for utc in ("2026-12-07T23:14", "2026-12-10T10:44", "2026-12-10T10:45",
                    "2026-12-12T15:00", "2026-12-24T15:00", "2027-01-08T15:00",
                    "2027-01-15T03:00"):
            with self.subTest(utc=utc):
                avisos = avisos_ativos(datetime.fromisoformat(utc).replace(tzinfo=timezone.utc))
                home, html = self.render("/", avisos)
                agenda, _ = self.render("/agenda", avisos)
                esperado = [(a.titulo, a.texto, a.acao, a.url)
                            for tipo in ("provao", "enem", "estudo")
                            for a in avisos if a.tipo == tipo]
                nomes = [label for tipo, label in (("provao", "Provão Paulista"),
                         ("enem", "Inscrições pelo Enem"), ("estudo", "Oportunidades"))
                         if any(a.tipo == tipo for a in avisos)]
                for p in (home, agenda):
                    self.assertEqual(p.secoes, bool(avisos))
                    self.assertEqual(p.css, bool(avisos))
                    self.assertEqual(p.categorias, nomes)
                    self.assertEqual([(a["titulo"], a["texto"], a["acao"], a["url"])
                                      for a in p.artigos], esperado)
                    self.assertTrue(all(a["id"] == a["descrita"] for a in p.artigos))
                    self.assertEqual(len({a["id"] for a in p.artigos}), len(avisos))
                self.assertEqual(home.link_agenda, bool(avisos))
                self.assertEqual(agenda.link_agenda, 0)
                self.assertEqual(home.atalhos, bool(avisos))
                self.assertEqual(agenda.atalhos, bool(avisos))
                if avisos:
                    self.assertLess(html.index('id="simulador"'), html.index('id="avisos"'))
                    self.assertLess(html.index('id="cursos"'), html.index('id="avisos"'))
                    self.assertLess(html.index('id="avisos"'), html.index('id="monitoria"'))

    def test_categoria_futura_nao_perde_aviso_nem_simula_uma_categoria_existente(self):
        atuais = avisos_ativos(datetime(2026, 12, 24, 15, tzinfo=timezone.utc))
        fixture = replace(atuais[0], tipo="categoria-sintetica", titulo="Aviso de teste",
                          texto="Conteúdo sintético.", acao="Ler aviso", url="/agenda")
        for url in ("/", "/agenda"):
            parser, _ = self.render(url, (fixture,))
            self.assertEqual(parser.categorias, ["Outros avisos"])
            self.assertEqual(len(parser.artigos), 1)
            self.assertEqual(parser.artigos[0]["titulo"], fixture.titulo)
            self.assertEqual(parser.artigos[0]["texto"], fixture.texto)
            self.assertEqual(parser.artigos[0]["acao"], fixture.acao)
            self.assertEqual(parser.artigos[0]["url"], fixture.url)


if __name__ == "__main__":
    unittest.main()
