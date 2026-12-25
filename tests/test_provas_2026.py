"""MP_CADERNOS_2026: diretório local com os 32 PDFs do portal da Vunesp.

Somente o teste documental usa pdftotext (Poppler). Nenhum teste baixa arquivos.
"""
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import unittest
from unittest.mock import patch

from provas_2026 import cadernos_2026


MANIFESTO = Path(__file__).resolve().parents[1] / "pesquisa" / "cadernos_2026.sha256"
DIAS = {
    "301": ("04.11.2026", 1, "PRIMEIRA", "LT-CNT"),
    "351": ("05.11.2026", 2, "PRIMEIRA", "MT-CHSA"),
    "311": ("16.11.2026", 1, "SEGUNDA", "LT-CNT"),
    "361": ("17.11.2026", 2, "SEGUNDA", "MT-CHSA"),
}


class Provas2026Test(unittest.TestCase):
    def test_pares_do_portal_por_aplicacao_dia_e_versao(self):
        self.assertEqual([d["codigo"] for d in cadernos_2026()], list(DIAS))
        for d in cadernos_2026():
            codigo = d["codigo"]
            data, dia, aplicacao, _ = DIAS[codigo]
            self.assertEqual((d["dia"], d["data"]), (dia, data[:5].replace(".", "/")))
            self.assertEqual(d["aplicacao"], "Principal" if aplicacao == "PRIMEIRA" else "Extra")
            self.assertEqual([p[0] for p in d["pares"]], list("1234"))
            for v, prova, gabarito in d["pares"]:
                for tipo, url in (("PROVA", prova), ("GABARITO", gabarito)):
                    base = f"https://stcdndev.blob.core.windows.net/lib/SEED2602/SEED2602_{codigo}_3EM_CAD0{v}_"
                    self.assertRegex(url, re.escape(base + tipo) + r"-[a-f0-9]{32}\.pdf$")

    def test_primeira_e_segunda_series_tem_todas_as_versoes(self):
        for serie in (1, 2):
            dias = cadernos_2026(serie)
            self.assertEqual([(d["aplicacao"], d["dia"]) for d in dias],
                             [("Principal", 1), ("Principal", 2), ("Extra", 1), ("Extra", 2)])
            arquivos = [url for d in dias for _, prova, gabarito in d["pares"] for url in (prova, gabarito)]
            self.assertEqual((len(arquivos), len(set(arquivos))), (32, 32))
            self.assertTrue(all(f"_{serie}EM_" in url for url in arquivos))

    def test_par_incompleto_nao_empresta_outra_versao(self):
        linhas = MANIFESTO.read_text().splitlines()
        reduzido = "\n".join(l for l in reversed(linhas) if "301_3EM_CAD02_GABARITO" not in l)
        with patch("provas_2026._MANIFESTO") as manifesto:
            manifesto.read_text.return_value = reduzido
            dias = cadernos_2026.__wrapped__()
        self.assertEqual([p[0] for p in dias[0]["pares"]], ["1", "3", "4"])
        self.assertTrue(all(len(d["pares"]) == 4 for d in dias[1:]))

    @unittest.skipUnless(os.environ.get("MP_CADERNOS_2026"), "forneça os PDFs oficiais da 3ª série")
    def test_hash_rodape_versao_e_sequencia_dos_32_pdfs(self):
        pasta = Path(os.environ["MP_CADERNOS_2026"])
        arquivos = MANIFESTO.read_text().splitlines()
        self.assertEqual(len(arquivos), 32)
        for linha in arquivos:
            digest, nome = linha.split()
            with self.subTest(pdf=nome):
                pdf = pasta / nome
                self.assertEqual(sha256(pdf.read_bytes()).hexdigest(), digest)
                texto = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], encoding="utf-8")
                _, codigo, _, cad, tipo = nome.split("_")
                data, dia, aplicacao, area = DIAS[codigo]
                self.assertIn("SARESP 2026", texto)
                if tipo.startswith("PROVA-"):
                    rodapes = set(re.findall(r"SEED2602\s*\|\s*(\d{3})-([A-Z-]+)-3ªS[eé]rieEM-(CAD0\d)", texto))
                    self.assertEqual(rodapes, {(codigo, area, cad)})
                    self.assertEqual(set(re.findall(r"CADERNO\s+([1-4])\b", texto)), {cad[-1]})
                    questoes = sorted(map(int, re.findall(r"QUESTÃO\s+(\d{2})\b", texto)))
                else:
                    self.assertIn(f"{codigo}. PROVA OBJETIVA", texto)
                    self.assertIn(f"3ª SÉRIE DO ENSINO MÉDIO - {aplicacao} APLICAÇÃO", texto)
                    self.assertIn(f"Versão {cad[-1]}", texto)
                    self.assertIn(data, texto)
                    questoes = [int(q) for q in re.findall(r"(\d+)\s+-\s+[A-E]\b", texto)]
                self.assertEqual(questoes, list(range(1, 49 if dia == 1 else 43)))
