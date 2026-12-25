"""Nota do boletim e comparação de acertos: contas certas, faixas certas e nada de nota guardada ou no endereço."""
import csv
from datetime import datetime
import io
import json
import re
import unittest
from html import unescape
from unittest.mock import patch

from analises import ANOS, SERIES, a_cada_cem, comparacao, distribuicao, itens_comparaveis, recorte
from app import app
from edicao import BRASILIA
from relatos_de_nota import faixa_da_nota, faixas_de_relatos

PRIVADA = (("Cache-Control", "private, no-store"), ("X-Robots-Tag", "noindex"), ("Referrer-Policy", "no-referrer"))


def visiveis(html, atributo):
    """Conteúdo dos parágrafos com o atributo que não estão escondidos."""
    return [unescape(re.sub(r"<[^>]+>", "", corpo)) for extra, corpo in re.findall(rf'<p {atributo}="[^"]*"([^>]*)>(.*?)</p>', html, re.S)
            if "hidden" not in extra]


class BoletimTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()
        self.relatos = faixas_de_relatos()

    def test_cada_nota_cai_na_sua_faixa(self):
        faixas = self.relatos["faixas"]
        self.assertEqual(sum(f["n"] for f in faixas), self.relatos["n"])
        for nota in ("0", "47,9", "60", "72,4", "85", "100"):
            r = self.c.post("/nota-final", data={"nota": nota})
            self.assertEqual(r.status_code, 200)
            i = faixa_da_nota(float(nota.replace(",", ".")), faixas)
            texto = visiveis(r.text, "data-leitura")
            self.assertEqual(len(texto), 1, nota)
            self.assertIn(f"{faixas[i]['n']} dos {self.relatos['n']}", texto[0])
            self.assertIn(f'data-faixa="{i}"', r.text)

    def test_nota_invalida_explica_o_que_digitar(self):
        for nota in ("", "abc", "101", "-1"):
            r = self.c.post("/nota-final", data={"nota": nota})
            self.assertEqual(r.status_code, 400, nota)
            self.assertRegex(r.text, r'id="erro-nota" role="alert" data-erro>Use a nota final do boletim, de 0 a 100')
            self.assertIn('aria-describedby="erro-nota"', r.text)
        self.assertRegex(self.c.get("/analises").text, r'id="erro-nota" role="alert" data-erro hidden>')

    def test_a_nota_nao_e_guardada_nem_vai_para_o_endereco(self):
        r = self.c.post("/nota-final", data={"nota": "72,4"})
        for cabecalho, valor in PRIVADA:
            self.assertEqual(r.headers[cabecalho], valor)
        self.assertNotRegex(r.text, r'(?:href|action)="[^"]*72[.,]4')
        self.assertNotIn("Set-Cookie", r.headers)
        # Um link antigo com a nota no endereço perde a nota no caminho.
        self.assertEqual(self.c.get("/nota-final?nota=72").location, "/analises#boletim")

    def test_sem_os_relatos_a_pagina_ainda_diz_o_que_fazer(self):
        with patch("boletim.faixas_de_relatos", return_value=None):
            r = self.c.get("/analises")
            self.assertEqual(self.c.post("/nota-final", data={"nota": "70"}).status_code, 200)
        self.assertEqual(r.status_code, 200)
        self.assertNotIn('name="nota"', r.text)
        datas = self.c.get("/agenda").text
        for texto in ("Minha nota parece errada", "Fui chamado e quero a vaga", "Ainda não fui chamado"):
            self.assertIn(texto, datas)

    def test_situacao_do_dia_ja_vem_aberta(self):
        for dia, situacao in ((7, "errada"), (17, "errada"), (18, "chamado"), (25, "chamado"), (26, "espera")):
            with patch("edicao.relogio_brasilia", return_value=datetime(2027, 1, dia, 12, tzinfo=BRASILIA)):
                html = self.c.get("/agenda").text
            self.assertEqual(re.findall(r'name="sorte" value="(\w+)" checked', html), [situacao], dia)

    def test_no_dia_do_boletim_a_comparacao_ja_abre_na_nota(self):
        for dia, modo in ((datetime(2027, 1, 6, 12), "acertos"), (datetime(2027, 1, 7, 0), "nota")):
            with patch("boletim.relogio_brasilia", return_value=dia.replace(tzinfo=BRASILIA)):
                html = self.c.get("/analises").text
                escolhida = self.c.get("/analises?serie=2").text
            self.assertEqual(re.findall(r'name="comparar" id="modo-\w+" value="(\w+)" checked', html), [modo])
            self.assertIn('value="acertos" checked', escolhida)  # quem veio por uma série quer comparar acertos


class CompararTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_as_nove_provas_batem_com_os_microdados(self):
        for ano in ANOS:
            for n, serie in enumerate(SERIES, 1):
                r = recorte(ano, n)
                self.assertEqual(sum(r["hist"]), distribuicao(ano, serie)[3], (ano, n))
                self.assertEqual(r["limite"], sum(itens_comparaveis(ano, serie).values()))
                for acertos in (0, r["limite"] // 2, r["limite"]):
                    partes = comparacao(acertos, r["hist"], r["acumulada"], r["total"])
                    self.assertEqual(sum(parte[1] for parte in partes), r["total"])
                    self.assertEqual(sum(a_cada_cem(partes)), 100)

    def test_painel_e_materia_contam_a_mesma_historia(self):
        painel = self.c.post("/analises", data=dict(ano="2025", serie="EM-3ª série", acertos="30"))
        materia = self.c.get("/analises/30-acertos-em-2025")
        r = recorte("2025", 3)
        cem = a_cada_cem(comparacao(30, r["hist"], r["acumulada"], r["total"]))
        self.assertEqual((cem, r["total"], r["hist"][30]), ([47, 3, 50], 310314, 9275))
        self.assertIn("Você ficou na frente de <b>47</b> de cada 100 alunos", painel.text)
        for pagina in (painel, materia):
            self.assertIn("310.314", pagina.text)
        for cabecalho, valor in PRIVADA:
            self.assertEqual(painel.headers[cabecalho], valor)

    def test_escolha_vem_no_endereco_e_acertos_nunca(self):
        html = self.c.get("/analises?ano=2024&serie=1").text
        self.assertRegex(html, r'<option value="2024" selected')
        self.assertNotIn("Você ficou na frente", html)
        r = self.c.get("/analises?ano=2025&serie=3&acertos=30")
        self.assertNotIn("Você ficou na frente", r.text)
        self.assertEqual(r.headers["X-Robots-Tag"], "noindex")

    def test_limite_muda_com_a_prova(self):
        for serie, limite in ((1, 90), (2, 88), (3, 88)):
            passou = self.c.post("/analises", data=dict(ano="2025", serie=serie, acertos=limite + 1))
            self.assertEqual(passou.status_code, 400)
            self.assertIn(f"Use um número inteiro de 0 a {limite}.", passou.text)
            self.assertEqual(self.c.post("/analises", data=dict(ano="2025", serie=serie, acertos=limite)).status_code, 200)

    def test_planilha_soma_a_turma_inteira(self):
        r = self.c.get("/analises/30-acertos-em-2025/distribuicao.csv")
        linhas = list(csv.DictReader(io.StringIO(r.get_data(as_text=True).lstrip("\ufeff")), delimiter=";"))
        self.assertEqual(sum(int(linha["registros"]) for linha in linhas), 310314)
        self.assertEqual(linhas[30]["registros"], "9275")
        self.assertIn("attachment", r.headers["Content-Disposition"])

    def test_dados_do_navegador_sao_os_do_servidor(self):
        html = self.c.get("/analises").text
        dados = json.loads(re.search(r"<script type=\"application/json\" data-provas>(.*?)</script>", html, re.S).group(1))
        for ano in ANOS:
            for n in (1, 2, 3):
                self.assertEqual(dados[ano][str(n)]["hist"], list(recorte(ano, n)["hist"]))


if __name__ == "__main__":
    unittest.main()
