import json
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import app
from pesquisa.relatos_sqlite import RelatosSQLite
from relatos_operacoes import CONSENTIMENTO


class PerdeuResposta:
    def __init__(self, banco):
        self.banco = banco
        self.perdeu = False

    def registrar(self, *args):
        recibo = self.banco.registrar(*args)
        if not self.perdeu:
            self.perdeu = True
            raise TimeoutError
        return recibo


class FormularioRelato(unittest.TestCase):
    oferta = "6a1ee0bdb1bc744f"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.caminho = Path(tmp.name) / "relatos.db"
        self.caminho.touch(mode=0o600)
        self.adaptador = PerdeuResposta(RelatosSQLite(self.caminho))
        config = patch.dict(app.config, PROVAO_RELATOS_SEGREDO=b"T" * 32)
        ext = patch.dict(app.extensions, relatos_armazenamento_verificado=self.adaptador)
        for ctx in (config, ext):
            ctx.start()
            self.addCleanup(ctx.stop)
        self.c = app.test_client()

    def extrair(self, resposta, campo):
        return re.search(fr'name="{campo}" value="([^"]+)"', resposta.text)[1]

    def formulario(self):
        r = self.c.get("/formulario", query_string={"oferta": self.oferta})
        return dict(operacao=self.extrair(r, "operacao"), oferta=self.oferta, grupo="A",
                    cota="EP", nota="0", confirmado=CONSENTIMENTO)

    def test_confirmacao_recupera_commit_e_conflito_nao_troca_recibo(self):
        f = self.formulario()
        r = self.c.post("/formulario", data=f)
        self.assertEqual(r.status_code, 503)
        self.assertIn("O envio ainda não foi confirmado", r.text)
        self.assertEqual(self.extrair(r, "operacao"), f["operacao"])
        self.assertNotIn('id="recibo"', r.text)
        r = self.c.post("/formulario", data=f)
        self.assertEqual(r.status_code, 200)
        self.assertIn('id="recibo"', r.text)
        self.assertEqual(r.headers["Cache-Control"], "private, no-store")
        self.assertNotIn("Location", r.headers)
        self.assertEqual(r.text, self.c.post("/formulario", data=f).text)
        r = self.c.post("/formulario", data=dict(f, nota="72,340"))
        self.assertEqual(r.status_code, 409)
        self.assertNotIn('id="recibo"', r.text)
        r = self.c.post("/formulario", data=dict(self.formulario(), nota="72,340"))
        self.assertEqual(r.status_code, 200)
        with sqlite3.connect(self.caminho) as db:
            conteudos = [json.loads(c) for c, in db.execute("SELECT conteudo FROM relatorio_privado")]
        self.assertEqual({c["nota_decimal"] for c in conteudos}, {"0", "72.340"})
        self.assertEqual(len(conteudos), 2)
        self.assertTrue(all("nome" not in c for c in conteudos))

    @staticmethod
    def peso(resposta):
        """O que esta tela traz de seu, sem o topo, o rodapé e as janelas, que são iguais em todas."""
        return len(resposta.text.split("<main", 1)[1].split("</main>", 1)[0].encode())

    def test_busca_validacao_periodo_sem_contar_recibo_no_get(self):
        r = self.c.get("/formulario?enviado=1")
        self.assertLessEqual(self.peso(r), 20000)
        self.assertNotIn("Relato enviado", r.text)
        self.assertIn("Encontre a oferta", r.text)
        self.assertNotIn("Medicina", r.text.split('id="opcoes"')[1].split("</div>")[0])
        r = self.c.get("/formulario?q=engenharia")
        self.assertIn("Próxima", r.text)
        self.assertEqual(r.text.count('class="rel-opcoes"'), 1)
        self.assertLessEqual(self.peso(r), 20000)
        self.assertLessEqual(self.peso(self.c.get(f"/formulario?oferta={self.oferta}")), 20000)
        r = self.c.get(f"/formulario?oferta={self.oferta}&ano=2026")
        self.assertNotIn('id="dataForm"', r.text)
        self.assertIn("Fale com a equipe", r.text)
        r = self.c.post("/formulario", data=dict(self.formulario(), nota="101", confirmado=""))
        self.assertEqual(r.status_code, 400)
        self.assertIn('aria-describedby="erro-nota"', r.text)
        self.assertIn('aria-describedby="erro-confirmado"', r.text)

    def test_vaga_inicial_zero_nao_rejeita_relato_sintetico(self):
        # Enfermagem em Botucatu: zero inicial no grupo B não prova que o
        # estudante não foi admitido por remanejamento. O teste não é um relato real.
        oferta = "c74ea7fefe2a31a2"
        r = self.c.get("/formulario", query_string={"oferta": oferta})
        f = dict(operacao=self.extrair(r, "operacao"), oferta=oferta, grupo="B",
                 cota="EP", nota="72,340", confirmado=CONSENTIMENTO)
        self.adaptador.perdeu = True
        r = self.c.post("/formulario", data=f)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["Referrer-Policy"], "same-origin")
        with sqlite3.connect(self.caminho) as db:
            c, = db.execute("SELECT conteudo FROM relatorio_privado").fetchone()
        self.assertEqual(json.loads(c)["grupo"], "B")

    def test_campos_ambiguos_ou_extras_nao_gravam(self):
        for campos in ({"nota": ["12", "90"]}, {"confirmado": [CONSENTIMENTO, ""]}, {"nome": "extra"}):
            resposta = self.c.post("/formulario", data={**self.formulario(), **campos})
            self.assertEqual(resposta.status_code, 400)
            self.assertNotIn('id="recibo"', resposta.text)
        with sqlite3.connect(self.caminho) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM relatorio_privado").fetchone(), (0,))

    def test_sem_adapter_ou_origem_externa_nao_escreve(self):
        f = self.formulario()
        r = self.c.post("/formulario", data=f, headers={"Origin": "https://site-externo.example"})
        self.assertEqual(r.status_code, 400)
        with patch.dict(app.extensions, relatos_armazenamento_verificado=None):
            r = self.c.post("/formulario", data=f)
            self.assertEqual(r.status_code, 503)
            self.assertNotIn(f["operacao"], r.text)
        with sqlite3.connect(self.caminho) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM relatorio_privado").fetchone()[0], 0)
