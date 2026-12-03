import unittest

from unittest.mock import patch

from app import app


class ResultadoEstudanteTest(unittest.TestCase):
    def consultar(self, **alteracoes):
        campos = {"ano": "2025", "serie": "EM-2ª série", "acertos": "55"}
        return app.test_client().post("/meu-resultado", data=campos | alteracoes)

    def test_projecao_e_comparacao(self):
        resposta = self.consultar()
        self.assertEqual(resposta.status_code, 200)
        self.assertNotIn("46–66 acertos", resposta.text)
        self.assertIn("93%", resposta.text)
        self.assertIn("Esta base conta 88 itens", resposta.text)
        compativel = self.consultar(ano="2024")
        self.assertIn("46–66 acertos", compativel.text)
        self.assertEqual(resposta.headers["Cache-Control"], "private, no-store")

    def test_simulado_nao_alimenta_a_faixa_historica(self):
        with patch("calculadora.projecao_historica", side_effect=AssertionError):
            for ano in ("2024", "2025", "2026"):
                with self.subTest(ano=ano):
                    resposta = self.consultar(ano=ano, origem_acertos="simulado")
                    self.assertEqual(resposta.status_code, 200)
                    self.assertIn("não usamos seus acertos para estimar", resposta.text)
                    self.assertNotIn("46–66 acertos", resposta.text)
        self.assertIn("microdados desta série usam 88 itens",
                      self.consultar(origem_acertos="simulado").text)

    def test_expectativa_substitui_projecao(self):
        resposta = self.consultar(expectativa="62")
        self.assertIn("62 acertos", resposta.text)
        self.assertIn("93%", resposta.text)
        self.assertNotIn("46–66", resposta.text)

    def test_sem_distribuicao_na_mesma_edicao(self):
        resposta = self.consultar(ano="2026")
        self.assertIn("ainda está indisponível", resposta.text)
        self.assertNotIn("93%", resposta.text)
        self.assertIn("46–66 acertos", resposta.text)

    def test_edicao_invalida_preserva_os_acertos(self):
        resposta = self.consultar(ano="1990")
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('value="55"', resposta.text)
