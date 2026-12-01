"""Fixtures fictícias; não armazenar extratos nominais de PDFs nos testes."""
import json
import unittest

from pesquisa.chamadas_fuvest import RAIZ, contar

FIX = """000.000 PESSOA FICTÍCIA      1/2
24010/0 Medicina (Bacharelado) - Integral
Faculdade de Medicina de Bauru

000.001 OUTRA PESSOA FICTÍCIA  2/2
12345/0 Curso de teste
Unidade de teste"""


class TestFuvest(unittest.TestCase):
    def test_apenas_agregados(self):
        self.assertEqual(contar(FIX, 2), {"24010/0": 1, "12345/0": 1})

    def test_falha_fechada(self):
        for texto in (FIX.replace("2/2", "1/2"), FIX.replace("Bauru", "Outra"), FIX+"\n999/0 Sem par",
                      FIX.replace("12345/0", "inválido"), FIX.split("\n\n")[0]):
            with self.subTest(), self.assertRaises(ValueError):
                contar(texto, 2)

    def test_contrato_publicavel(self):
        dados = json.loads((RAIZ/"static/pesquisa/chamadas_fuvest.json").read_text())
        self.assertIsNone(dados["grupo"])
        self.assertEqual(dados["vinculos_verificados"][0]["oferta_id"], "6a1ee0bdb1bc744f")
        self.assertEqual([(c["chamada"], sum(c["por_codigo"].values()), c["por_codigo"].get("24010/0", 0))
                          for c in dados["chamadas"]], [(4, 288, 1), (5, 102, 0), (6, 35, 0)])
