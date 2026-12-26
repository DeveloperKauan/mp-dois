"""O site conta ocorrências, nunca os valores do aluno."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import os
import re
import sqlite3

from flask import Flask

from app import app
from alcance import _guardar
from seo import configurar_seo

ORIGEM = "https://mp-dois.onrender.com"
EVENTO = ["capa", "google", "pequena", "vista"]


class Alcance(TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.banco = str(Path(pasta.name) / "teste.db")
        self.chave = "apenas-para-teste-local-" * 2
        mudanca = patch.dict(app.config, USO_ATIVO=True, USO_ORIGEM=ORIGEM, USO_TOKEN=self.chave,
                             USO_BANCO=self.banco)
        mudanca.start()
        self.addCleanup(mudanca.stop)
        self.c = app.test_client()

    def postar(self, d, **headers):
        return self.c.post("/eventos/uso", json=d, base_url=ORIGEM, headers={"Origin": ORIGEM, **headers})

    def resumo(self):
        return self.c.get("/api/alcance", base_url=ORIGEM, headers={"Authorization":"Bearer " + self.chave})

    def test_agrega_sem_identificadores(self):
        with redirect_stdout(StringIO()) as log:
            for _ in range(3):
                r = self.postar(EVENTO, Referer=ORIGEM + "/?q=MARCADOR", Cookie="privado=nome-aluno")
                self.assertEqual(r.status_code, 204)
                self.assertIn("no-store", r.headers["Cache-Control"])
                self.assertNotIn("Set-Cookie", r.headers)
        r = self.resumo()
        self.assertEqual(len(r.json), 1)
        self.assertEqual(r.json[0][2:], EVENTO + [3])
        self.assertIn("no-store", r.headers["Cache-Control"])
        self.assertIn("noindex", r.headers["X-Robots-Tag"])
        self.assertEqual(log.getvalue().count("mp_uso_v1"), 3)
        for proibido in ("nome-aluno", "MARCADOR", "127.0.0.1", self.chave):
            self.assertNotIn(proibido, log.getvalue() + r.text)

    def test_recusa_conteudo_livre_e_outras_origens(self):
        with redirect_stdout(StringIO()) as log:
            self.assertEqual(self.postar(EVENTO, Origin="https://provao.onrender.com").status_code, 403)
            self.assertEqual(self.postar(EVENTO, **{"Sec-Fetch-Site":"cross-site"}).status_code, 403)
            for d in ({"nota":1}, EVENTO + ["nome"], EVENTO[:3]+["resultado"], ["ficha","google","pequena","busca_ok"],
                      ["MARCADOR"] + EVENTO[1:], ["capa",{},1,2], ["z"*900]):
                self.assertEqual(self.postar(d).status_code, 400)
            self.assertEqual(self.c.post("/eventos/uso?nota=100", base_url=ORIGEM, json=EVENTO,
                                         headers={"Origin":ORIGEM}).status_code, 400)
            self.assertEqual(log.getvalue(), "")
        self.assertFalse(Path(self.banco).exists())

    def test_sem_medicao_em_pagina_privada_ou_com_preferencia(self):
        script = "/static/mp/uso.js"
        for p in ("/inicio", "/salvos", "/formulario", "/alcance", "/ofertas/2026/invalida"):
            self.assertNotIn(script, self.c.get(p, base_url=ORIGEM).text)
        self.assertNotIn(script, self.c.get("/").text)
        for cab in ({"DNT":"1"}, {"Sec-GPC":"1"}):
            self.assertNotIn(script, self.c.get("/", base_url=ORIGEM, headers=cab).text)
            self.assertEqual(self.postar(EVENTO, **cab).status_code,204)
        with patch.dict(app.config, USO_ATIVO=False):
            self.assertNotIn(script, self.c.get("/", base_url=ORIGEM).text)
            self.assertEqual(self.postar(EVENTO).status_code,204)
        self.assertFalse(Path(self.banco).exists())
        self.assertIn(script, self.c.get("/", base_url=ORIGEM).text)

    def test_painel_publico_sem_dados_e_sem_chave(self):
        pagina = self.c.get("/alcance", base_url=ORIGEM)
        self.assertNotIn(self.chave,pagina.text)
        self.assertIn("noindex",pagina.headers["X-Robots-Tag"])
        self.assertIn("no-store",pagina.headers["Cache-Control"])
        self.assertNotIn("/alcance",self.c.get("/sitemap.xml").text)
        self.assertIn("frame-ancestors 'none'",pagina.headers["Content-Security-Policy"])
        for rota in ("/api/alcance", "/api/alcance?token=" + self.chave):
            self.assertEqual(self.c.get(rota).status_code,403)
        with patch.dict(app.config,USO_TOKEN=""):
            self.assertEqual(self.c.get("/api/alcance").status_code,404)
        self.assertEqual(self.resumo().json,[])

    def test_concorrencia_e_expiracao(self):
        from alcance import _dia
        _guardar(self.banco, ["2001-01-01","local",*EVENTO])
        with ThreadPoolExecutor(max_workers=4) as t:
            list(t.map(lambda i: _guardar(self.banco, [_dia().isoformat(),"local",*EVENTO]),range(32)))
        self.assertEqual(len(self.resumo().json),1)
        self.assertEqual(self.resumo().json[0][-1],32)

    def test_falha_no_disco_nao_interrompe_o_site(self):
        with patch("alcance._guardar",side_effect=sqlite3.OperationalError), redirect_stdout(StringIO()) as log:
            with self.assertLogs(app.logger, "WARNING"):
                self.assertEqual(self.postar(EVENTO).status_code,204)
            self.assertIn("mp_uso_v1",log.getvalue())

    def test_marca_guia_e_verificacao_publica(self):
        home = self.c.get("/").text
        self.assertIn("<title>Meu Provão |",home)
        dado = json.loads(re.search(r'<script type="application/ld\+json">(.+?)</script>',home).group(1))
        self.assertIn("Meu Provao",dado["alternateName"])
        self.assertIn("https://linktr.ee/contatomeuprovao",dado["publisher"]["sameAs"])
        guia = self.c.get("/provao-paulista").text
        self.assertIn("Boletim da 3ª série",guia)
        self.assertIn("2027-01-07",guia)
        self.assertIn("2027-01-18",guia)
        self.assertIn('/provao-paulista)',self.c.get('/llms.txt').text)
        for token,publico in (("teste_de_verificacao_1234",True), ('aaaaa"><script>nao</script>',False)):
            with patch.dict(os.environ,GOOGLE_SITE_VERIFICATION=token):
                outro = Flask("teste")
                configurar_seo(outro,ORIGEM)
                self.assertEqual(outro.jinja_env.globals["verificacao_google"],token if publico else "")
        with patch.dict(app.jinja_env.globals,verificacao_google="teste_de_verificacao_1234"):
            self.assertIn('name="google-site-verification" content="teste_de_verificacao_1234"',self.c.get("/").text)
            self.assertNotIn('google-site-verification',self.c.get("/agenda").text)
