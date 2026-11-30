import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class VinculoIcmcTest(unittest.TestCase):
    pasta = Path(__file__).resolve().parents[1]

    def vincular(self, trecho):
        with tempfile.TemporaryDirectory() as pasta:
            lista = Path(pasta) / "lista.txt"
            lista.write_text(trecho, encoding="utf-8")
            resultado = subprocess.check_output([sys.executable, "pesquisa/vinculos.py", str(lista)], cwd=self.pasta)
        return json.loads(resultado)

    def test_codigo_so_vincula_com_turno_e_unidade_exatos(self):
        texto = "CANDIDATO ***123** A USP - 55071/4 - Estatística e Ciência de Dados (Bacharelado) - Integral - Instituto de Ciências Matemáticas e de Computação"
        self.assertFalse(self.vincular(texto))

    def test_vincula_descricao_recomposta_em_duas_linhas(self):
        prefixo = "CANDIDATO ***123** A "
        texto = (prefixo + "USP - 55071/4 - Estatística e Ciência de Dados (Bacharelado) - Noturno - Instituto de Ciências Matemáticas e de\n"
                 + " " * len(prefixo) + "Computação")
        resultado = self.vincular(texto)
        self.assertEqual([(v["local"], v["codigo"], v["ingresso"]) for v in resultado],
                         [("USP · São Carlos", "55071/4", 2026)])
