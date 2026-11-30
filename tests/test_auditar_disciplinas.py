import unittest
from collections import Counter

from pesquisa.auditar_disciplinas import compatibilidade, composicao


class AuditoriaDisciplinasTest(unittest.TestCase):
    def test_composicao_nominal_totaliza_90_itens(self):
        for ano in ("2023", "2024", "2025"):
            for serie in (1, 2, 3):
                self.assertEqual(sum(composicao(ano, f"EM-{serie}ª série").values()), 90)
        self.assertEqual(composicao("2025", "EM-1ª série")["soc"], 0)
        self.assertEqual(composicao("2025", "EM-2ª série")["fil"], 0)

    def test_identifica_divisor_incompativel_com_numero_nominal(self):
        dados = Counter({(0, 0): 5, (5, 29.4): 5, (17, 100): 1})
        self.assertEqual(compatibilidade(dados, 18),
                         dict(pares=11, itens_previstos=18, desvios_do_previsto=6, divisor_compativel=17))

    def test_zero_em_materia_nao_aplicada_nao_determina_divisor(self):
        dados = Counter({(0, 0): 55})
        self.assertIsNone(compatibilidade(dados, 0)["divisor_compativel"])
        self.assertEqual(compatibilidade(dados, 0)["nao_zeros"], 0)
