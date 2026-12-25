"""Estudar: treino sem gabarito à vista, provas oficiais ligadas ao caderno certo e textos de orientação."""
from html import unescape
import re
import unittest
from unittest.mock import patch

from werkzeug.datastructures import MultiDict

from app import app
from provas_2026 import cadernos_2026
from treino import ITENS, NOMES, RODADAS, corrigir


def alternativas_da_questao(html, i):
    bloco = html.split(f'id="enunciado-{i}"', 1)[1].split("</div>\n</div>", 1)[0]
    return re.findall(r'<label class="alternativa([^"]*)">', bloco)


class TreinoTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_banco_de_questoes(self):
        self.assertEqual((len(RODADAS), len(NOMES), len(ITENS)), (4, 4, 16))
        self.assertEqual(len({q.enunciado for q in ITENS}), 16)
        for q in ITENS:
            self.assertEqual(len(set(q.alternativas)), 4)
            self.assertIn(q.gabarito, range(4))
            self.assertTrue(q.explicacao and q.tarefa)

    def test_pagina_nao_entrega_o_gabarito(self):
        for n, rodada in enumerate(RODADAS, 1):
            html = unescape(self.c.get(f"/estudar?treino={n}").text)
            for q in rodada:
                self.assertIn(q.enunciado, html)
                self.assertNotIn(q.explicacao, html)
            self.assertNotRegex(html, r'class="alternativa (certa|errada)|gabarito"')

    def test_sem_javascript_a_rodada_e_corrigida_no_servidor(self):
        for n, rodada in enumerate(RODADAS, 1):
            respostas = {f"item{i}": str(q.gabarito) for i, q in enumerate(rodada)}
            r = self.c.post("/estudar", data={"treino": str(n), **respostas})
            self.assertEqual(r.status_code, 200)
            self.assertIn("data-fim-titulo>Gabaritou!</h2>", r.text)
            for q in rodada:
                self.assertIn(q.explicacao, unescape(r.text))
            for cabecalho, valor in (("Cache-Control", "private, no-store"), ("X-Robots-Tag", "noindex"), ("Referrer-Policy", "no-referrer")):
                self.assertEqual(r.headers[cabecalho], valor)
        errada = {**{f"item{i}": str(q.gabarito) for i, q in enumerate(RODADAS[0])}, "item1": "3"}
        r = self.c.post("/estudar", data={"treino": "1", **errada})
        self.assertIn("data-fim-titulo>Três de quatro</h2>", r.text)
        self.assertEqual(alternativas_da_questao(r.text, 1), ["", "", " certa", " errada"])
        self.assertIn('data-abre="levar"', r.text)

    def test_resposta_incompleta_ou_estranha_nao_mostra_nada(self):
        for dados in ({"treino": "1"}, {"treino": "9"}, {"treino": "1", "item0": "99", "item1": "0", "item2": "0", "item3": "0"}):
            r = self.c.post("/estudar", data=dados)
            self.assertEqual(r.status_code, 400)
            self.assertNotIn('class="alternativa certa', r.text)
        repetida = MultiDict([(f"item{i}", "0") for i in range(4)] + [("item0", "1")])
        self.assertIsNone(corrigir(repetida, 1))

    def test_correcao_por_questao_usada_pelo_navegador(self):
        for i, q in enumerate(ITENS):
            r = self.c.post("/prepara/corrigir", data=dict(item=i, resposta=(q.gabarito + 1) % 4))
            self.assertEqual((r.json["correta"], r.json["explicacao"]), (q.gabarito, q.explicacao))
            self.assertIn("no-store", r.headers["Cache-Control"])
        for item, resposta in ((-1, 0), (16, 2), (0, "x"), (0, 4)):
            self.assertEqual(self.c.post("/prepara/corrigir", data=dict(item=item, resposta=resposta)).status_code, 400)


class ProvasTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_cada_caderno_abre_a_sua_prova_e_o_seu_gabarito(self):
        for serie in (1, 2, 3):
            for d in cadernos_2026(serie):
                self.assertEqual([v for v, _, _ in d["pares"]], list("1234"))
                v, prova, gabarito = d["pares"][1]
                html = self.c.get(f"/estudar/provas?codigo={d['codigo']}&versao={v}").text
                self.assertIn(f"{serie}ª série, {d['dia']}º dia, caderno {v}", html)
                self.assertRegex(html, rf'data-elo="1" href="{re.escape(gabarito)}" rel="noreferrer"')
                self.assertRegex(html, rf'data-elo="0" href="{re.escape(prova)}" rel="noreferrer"')

    def test_sem_lista_de_cadernos_o_portal_continua_a_mao(self):
        with patch("jornada.cadernos_2026", return_value=()):
            r = self.c.get("/estudar/provas")
        self.assertEqual(r.status_code, 200)
        self.assertIn('href="https://provaopaulistaseriado.vunesp.com.br/"', r.text)
        self.assertNotIn("SEED2602_", r.text)

    def test_soma_dos_dois_dias_e_privada(self):
        r = self.c.post("/estudar/provas", data={"serie": "EM-1ª série", "dia1": "30", "dia2": "25"})
        self.assertIn("<b>55</b> de 90 acertos", r.text)
        self.assertEqual((r.headers["Cache-Control"], r.headers["X-Robots-Tag"]), ("private, no-store", "noindex"))
        ruim = self.c.post("/estudar/provas", data={"serie": "EM-1ª série", "dia1": "49", "dia2": "25"})
        self.assertEqual(ruim.status_code, 400)
        self.assertIn("1º dia: use um número inteiro de 0 a 48.", ruim.text)

    def test_nota_no_endereco_e_descartada(self):
        r = self.c.get("/estudar/provas?serie=2&acertos=55")
        self.assertEqual(r.status_code, 302)
        self.assertNotIn("55", r.location)


class TextosTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_regras_citam_pesos_minimo_e_edital(self):
        html = self.c.get("/estudar/edital").text
        for texto in ("22", "25", "30", "20"):
            self.assertIn(texto, html)
        self.assertIn("Edital-n-10---Provo-Paulista-2026", html)
        self.assertNotIn("menos de 4 pontos", html)

    def test_correcao_de_dado_chega_com_o_curso(self):
        r = self.c.get("/links?correcao=c1b4f548dfc53212", follow_redirects=True)
        self.assertIn("Psicologia", r.text)
        self.assertEqual(r.headers["X-Robots-Tag"], "noindex")

    def test_oficina_de_redacao_nao_recebe_texto(self):
        self.assertEqual(self.c.post("/estudar/redacao", data={"texto": "x"}).status_code, 405)
        html = self.c.get("/estudar/redacao").text
        self.assertIn("O texto não é enviado", html)
        self.assertNotRegex(html, r'<textarea[^>]* name=')
        for rota in ("/redacao/enviar", "/redacao/corrigir", "/redacao/monitor/listar", "/redacao/publicar_seed"):
            self.assertEqual(self.c.post(rota).status_code, 503, rota)


if __name__ == "__main__":
    unittest.main()
