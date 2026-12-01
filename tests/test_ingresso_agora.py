import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from app import app


class IngressoAgoraTest(unittest.TestCase):
    def setUp(self):
        self.cliente = app.test_client()

    def destaque(self, resposta):
        return resposta.text.split('<section class="plan-painel plan-agora"', 1)[1].split("</section>", 1)[0]

    def test_2027_mostra_boletim_antes_de_pedir_nota_e_nao_inventa_publicacao(self):
        with patch("planejamento.datetime") as relogio:
            relogio.now.return_value = datetime(2026, 12, 1, tzinfo=ZoneInfo("America/Sao_Paulo"))
            r = self.cliente.get("/nota-final")
            h = self.destaque(r)
            self.assertIn("Desempenho no Seriado III", h)
            self.assertIn('datetime="2027-01-07"', h)
            self.assertIn("sem preencher uma nota", h)
            self.assertLess(r.text.index("titulo-agora"), r.text.index("Nota do boletim"))
            self.assertNotIn("boletim disponível", h)
            r2 = self.cliente.post("/nota-final", data={"ingresso": 2027, "semestre": 2})
            self.assertIn("Desempenho no Seriado III", self.destaque(r2))
            self.assertIn("Março de 2027", r2.text)
            self.assertNotIn("2ª chamada prevista", r2.text)

    def test_depois_do_boletim_proxima_chamada_sem_inventar_data_no_semestre_2(self):
        with patch("planejamento.datetime") as relogio:
            relogio.now.return_value = datetime(2027, 1, 9, tzinfo=ZoneInfo("America/Sao_Paulo"))
            h = self.destaque(self.cliente.get("/nota-final"))
            self.assertIn("1ª chamada prevista", h)
            self.assertIn('datetime="2027-01-18"', h)
            self.assertNotIn("Ainda está esperando o boletim?", h)
            h2 = self.destaque(self.cliente.post("/nota-final", data={"ingresso": 2027, "semestre": 2}))
            self.assertIn("Março de 2027", h2)
            self.assertIn("Ainda sem dia definido", h2)
            h3 = self.destaque(self.cliente.post("/nota-final", data={"ingresso": 2026, "semestre": 1}))
            self.assertNotIn("Março de 2027", h3)
            self.assertNotIn("1ª chamada prevista", h3)

    def test_ficha_atual_da_opcao_e_historico_sao_acoes_distintas(self):
        r = self.cliente.post("/nota-final", data={"ingresso": 2027, "nota": "75",
                                                  "oferta": "6a1ee0bdb1bc744f"})
        self.assertIn('action="/ofertas/2026/6a1ee0bdb1bc744f" class="plan-opcao-acoes"', r.text)
        self.assertIn('formaction="/ofertas/2026/6a1ee0bdb1bc744f#historico">Ver histórico do ingresso 2026', r.text)
        self.assertIn('name="acompanhar_nota" value="75"', r.text)
        self.assertEqual(r.headers["Cache-Control"], "private, no-store")
        ficha = self.cliente.post("/ofertas/2026/6a1ee0bdb1bc744f", data={
            "acompanhar_ingresso":"2027", "acompanhar_semestre":"1",
            "acompanhar_nota":"75", "acompanhar_oferta":"6a1ee0bdb1bc744f"})
        self.assertIn('Voltar às minhas opções', ficha.text)
        self.assertIn('name="nota" value="75"', ficha.text)
        self.assertEqual(ficha.headers["Cache-Control"], "private, no-store")

    def test_busca_do_cenario_de_2028_nao_confunde_com_processo_2027(self):
        cenario = {"coorte": "regular_2027", "p1": "55", "p2": "56", "q": "Medicina Bauru"}
        plano = self.cliente.post("/planejar", data=cenario)
        self.assertIn("O catálogo de 2027 ajuda", plano.text)
        busca = self.cliente.post("/cursos-e-vagas", data=cenario)
        self.assertIn("planejando o ingresso em <strong>2028", busca.text)
        self.assertNotIn("curso-conferir", busca.text)
        url = "/ofertas/2026/6a1ee0bdb1bc744f"
        ficha = self.cliente.post(url, data=cenario)
        self.assertIn("Referência para escolher onde estudar", ficha.text)
        self.assertIn("Esta ficha traz as vagas de 2027, não as do seu ingresso", ficha.text)
        self.assertIn('name="p2" value="56"', ficha.text)
        self.assertEqual(ficha.text.count("Voltar ao meu cenário"), 1)
        self.assertNotIn('id="notas"', ficha.text)
        self.assertEqual(ficha.headers["Cache-Control"], "private, no-store")
        self.assertIn('id="notas"', self.cliente.post(url, data={**cenario, "coorte":"regular_2026"}).text)

    def test_base_de_2026_ausente_nao_parece_erro_do_aluno(self):
        r = self.cliente.post("/planejar", data={"coorte":"regular_2027", "p2":"57"})
        self.assertIn("A base comparável de 2026 ainda não está disponível aqui.", r.text)
        r = self.cliente.post("/planejar", data={"coorte":"regular_2027"})
        self.assertIn("Informe pelo menos um total de acertos", r.text)
