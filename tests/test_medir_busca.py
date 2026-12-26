"""Exportações sintéticas. Não enviar os dados da propriedade para este repositório."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ferramentas.medir_busca import comparar, ler, resumo


class MedirBuscaTest(unittest.TestCase):
    def ler_csv(self, texto):
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "paginas.csv"
            caminho.write_text(texto, encoding="utf-8-sig")
            return ler(caminho)

    def test_soma_antes_de_dividir(self):
        grupos = self.ler_csv("Páginas principais;Cliques;Impressões;CTR\n"
                              "https://mp-dois.onrender.com/ofertas/2026/a;10;100;10%\n"
                              "https://mp-dois.onrender.com/ofertas/2026/b;20;1.900;1,05%\n")
        self.assertEqual(resumo(grupos["Fichas do Provão"]), "30 / 2000 / 1,50%")

    def test_distingue_ausencia_de_zero_e_omite_parametros(self):
        grupos = self.ler_csv("Top pages,Clicks,Impressions\n"
                              "https://mp-dois.onrender.com/calculadora/enem-sisu?utm_source=teste,0,500\n")
        with redirect_stdout(StringIO()) as saida:
            comparar({}, grupos)
        self.assertIn("sem linha", saida.getvalue())
        self.assertIn("0 / 500 / 0,00%", saida.getvalue())
        self.assertNotIn("utm_source", saida.getvalue())

    def test_recusa_consultas_e_outra_propriedade(self):
        for fonte in ("Queries,Clicks,Impressions\nconsulta,1,2", "Page,Clicks,Impressions\nhttps://example.org,1,3"):
            with self.assertRaises(ValueError):
                self.ler_csv(fonte)
