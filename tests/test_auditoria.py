import unittest
from fractions import Fraction

from pesquisa.auditar_resultados import por_acertos, ranking, relatorio


class AuditoriaTest(unittest.TestCase):
    def test_empates_no_ranking_usam_mesmo_posto(self):
        self.assertEqual(ranking([Fraction(1, 2), Fraction(2, 4), Fraction(1, 1), Fraction(1, 3)]),
                         [2, 2, 1, 4])

    def test_mediana_inclui_empates(self):
        resultado = por_acertos({"hist": {"0": 1, "30": 4, "90": 1}, "completos": 6, "registros": 8}, 30)
        self.assertEqual(resultado, dict(acertos=30, mediana=30, total=6, fora=2,
                                         abaixo=1, empatados=4, acima=1))

    def test_resultados_do_retrato(self):
        r = relatorio()
        self.assertEqual(r["desempenho_2025_3"]["empatados"], 9275)
        self.assertEqual([r["preferencias"][i]["universo"] for i in (1, 5, 10)], [925, 803, 595])
        for minimo, ranking in r["preferencias"].items():
            for linha in ranking["sobem"] + ranking["descem"]:
                self.assertGreaterEqual(linha["vagas"], minimo)
                self.assertEqual(linha["pos_todas"] - linha["pos_primeiras"], linha["variacao"])
        self.assertEqual([r["projecoes"][s]["cobertura_percentual"] for s in ("1", "2")], [61.24, 74.22])
