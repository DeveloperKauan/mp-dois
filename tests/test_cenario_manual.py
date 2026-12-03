import unittest
from unittest.mock import patch

from app import app
from planejamento import dados_cenario, estado_cenario


class CenarioSemEdicao(unittest.TestCase):
    def test_seletor_distingue_anos_e_orienta_modo_manual(self):
        c = app.test_client()
        for url in ("/planejar", "/planejar?coorte=regular_2027"):
            with self.subTest(url=url):
                resposta = c.get(url)
                self.assertEqual(resposta.status_code, 200)
                self.assertIn("Conclusão 2027 · 2025/2026/2027", resposta.text)
                self.assertIn("EJA 2026 · só III: 2026", resposta.text)
                self.assertIn("Outros anos ou não sei</option>", resposta.text)
                self.assertIn('aria-describedby="trajetoria-ajuda"', resposta.text)
                self.assertIn("itens 1.6.1 e 1.6.2", resposta.text)

    def test_sem_regra_independe_de_lote_e_nao_projeta(self):
        estado = estado_cenario(dict(coorte="manual", p1="0", p3="12", origem3="expectativa",
                                     meta_pessoal_iii="65", pratica_redacao="tese",
                                     referencia="123", red="20", meta="75"))
        self.assertTrue({"referencia", "red", "meta"}.isdisjoint(estado))
        with patch("planejamento.comparar_etapa", side_effect=AssertionError), \
             patch("planejamento.projecao_historica", side_effect=AssertionError):
            plano, erros = dados_cenario(estado, {})
        self.assertFalse(erros)
        self.assertIsNone(plano["ingresso"])
        self.assertIsNone(plano["total"])
        self.assertEqual(plano["pares"], [])
        self.assertEqual([e["ano"] for e in plano["etapas"]], [None] * 3)
        self.assertEqual([e["valor"] for e in plano["etapas"]], [0, None, 12])
        self.assertEqual(plano["etapas"][2]["origem"], "expectativa")
        self.assertEqual(plano["meta_pessoal_iii"], 65)

    def test_ficha_nao_aplica_regra_2026_ao_plano_manual(self):
        c = app.test_client()
        with patch("ofertas.conferir_curso", side_effect=AssertionError):
            resposta = c.post("/ofertas/2026/6a1ee0bdb1bc744f",
                              data=dict(coorte="manual", p3="77", tipo_resultado="acertos", valor_resultado="77"))
        self.assertEqual(resposta.status_code, 200)
        self.assertNotIn('id="notas"', resposta.text)
        self.assertIn("Você não definiu a edição", resposta.text)
