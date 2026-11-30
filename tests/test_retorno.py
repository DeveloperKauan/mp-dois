import unittest
from app import app
from ofertas import catalogo
from retorno import referencias_boletim

class RetornoTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()
        self.ofertas = {
            inst: next(k for k,o in catalogo().items() if o["local"].startswith(inst + " · "))
            for inst in ("USP", "FATEC")
        }

    def enviar(self, inst, tipo, valor):
        return self.c.post("/ofertas/2026/" + self.ofertas[inst],
                           query_string={"codigo_chamada": "55071/4"},
                           data={"tipo_resultado": tipo, "valor_resultado": valor})

    def test_acertos_regra_e_limites(self):
        acima = self.enviar("USP", "acertos", "22")
        self.assertEqual(acima.status_code, 200)
        self.assertIn("Você atingiu o mínimo de 22 acertos", acima.text)
        self.assertIn("Isso não confirma aprovação", acima.text)
        for label in ("Menores notas relatadas", "Mediana dos relatos", "Escolhas por vaga",
                      "Chamadas anteriores", "Previsão de aprovação"):
            self.assertIn(label, acima.text)
        self.assertIn("abaixo do mínimo", self.enviar("USP", "acertos", "21").text)
        self.assertIn("não tem esse piso", self.enviar("FATEC", "acertos", "10").text)
        self.assertIn('role="alert"', self.enviar("USP", "acertos", "22,2").text)
        self.assertIn('role="alert"', self.enviar("USP", "acertos", "abc").text)
        self.assertEqual(acima.headers["Cache-Control"], "private, no-store")
        self.assertEqual(acima.headers["X-Robots-Tag"], "noindex")
        self.assertNotIn("valor_resultado=22", acima.text)

    def test_faixa_comparecida_sem_corte(self):
        r = self.enviar("USP", "boletim", "74,1")
        self.assertIn("78 de 173", r.text)
        self.assertIn("70 a menos de 80", r.text)
        self.assertIn("Amostra geral de 2025, não do curso.", r.text)
        self.assertIn("Sem dados para prever", r.text)
        self.assertIn("25 de 173", self.enviar("USP", "boletim", "100").text)
        self.assertNotIn("Você atingiu", r.text)
        self.assertIn('role="alert"', self.enviar("USP", "boletim", "101").text)

    def test_mediana_da_faixa(self):
        faixa = {"n": 20, "faixas": [{"de": 0, "ate": 70, "n": 10},
                                     {"de": 70, "ate": 100, "n": 10}]}
        r = referencias_boletim(faixa)
        self.assertEqual(r["menores"], "Abaixo de 70")
        self.assertEqual(r["mediana"], "0 a 100")
