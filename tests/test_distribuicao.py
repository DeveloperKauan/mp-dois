"""Confere a paridade da alternativa em texto e os contratos de escala."""
import gzip
import re
import unittest

from analises import ANOS, distribuicao, itens_comparaveis, ler
from app import app


def linhas_tabela(html):
    tabela = re.search(r'<details class="distribuicao-dados" .*?</details>', html, re.S).group()
    linhas = re.findall(r'<th scope="row">(\d+)(?: <small[^>]*>[^<]+</small>)?</th><td>([\d.]+)</td>', tabela)
    return [(int(k), int(n.replace(".", ""))) for k, n in linhas]


class DistribuicaoTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()
        self.terceira = {"ano": "2025", "serie": "EM-3ª série"}

    def test_todas_as_tabelas_usam_o_mesmo_recorte_e_denominador(self):
        for ano in ANOS:
            for serie in ler(ano + ".json"):
                with self.subTest(ano=ano, serie=serie):
                    pagina = self.c.post("/analises", data=dict(ano=ano, serie=serie))
                    _, hist, _, n, _ = distribuicao(ano, serie)
                    limite = sum(itens_comparaveis(ano, serie).values())
                    linhas = linhas_tabela(pagina.text)
                    self.assertEqual(linhas, list(enumerate(hist[:limite + 1])))
                    self.assertEqual(n, sum(qtd for _, qtd in linhas))
                    self.assertIn(f'viewBox="0 0 {limite + 1} 48"', pagina.text)
                    self.assertIn(f"0 a {limite} acertos</caption>", pagina.text)
                    self.assertIn("primeiro total", self.c.post("/analises",
                        data=dict(ano=ano, serie=serie, acertos="0")).text)

    def test_artigo_e_painel_compartilham_contagens_e_seo_sem_depender_do_host(self):
        host = {"Host": "previa.example.test"}
        caminho = "/analises/30-acertos-em-2025"
        artigo = self.c.get(caminho, headers=host)
        painel = self.c.post("/analises", data=dict(self.terceira, acertos="30"), headers=host)
        self.assertEqual(linhas_tabela(artigo.text), linhas_tabela(painel.text))
        self.assertEqual(linhas_tabela(artigo.text)[30], (30, 9275))
        for resposta, rota in ((artigo, caminho), (painel, "/analises")):
            self.assertIn(f'rel="canonical" href="https://mp-dois.onrender.com{rota}"', resposta.text)
            for trecho in ("47,45%", "2,99%", "49,56%", "310.314"):
                self.assertIn(trecho, resposta.text)
            self.assertLess(len(resposta.data), 35_000)
            self.assertLess(len(gzip.compress(resposta.data)), 8_000)
        self.assertNotIn("acertos=30", artigo.text)
        self.assertNotIn("acertos=30", painel.text)
        self.assertEqual(painel.headers["Cache-Control"], "private, no-store")
        self.assertEqual(painel.headers["Referrer-Policy"], "no-referrer")
        self.assertEqual(painel.headers["X-Robots-Tag"], "noindex")

    def test_origem_e_escala_controlam_a_comparacao(self):
        for serie in ("EM-2ª série", "EM-3ª série"):
            recorte = dict(self.terceira, serie=serie)
            for nota in ("0", "30", "88", "90"):
                simulacao = self.c.post("/analises", data=dict(recorte, origem_acertos="simulado", acertos=nota))
                self.assertIn(f"Seu simulado tem {nota} acertos de 90. Não calculamos sua posição", simulacao.text)
                self.assertNotIn('class="posicoes"', simulacao.text)
            oficial = self.c.post("/analises", data=dict(recorte, origem_acertos="prova", acertos="88"))
            self.assertIn("Com 88 acertos", oficial.text)
            invalido = self.c.post("/analises", data=dict(recorte, origem_acertos="prova", acertos="89"))
            self.assertIn('role="alert">Informe um número inteiro de 0 a 88', invalido.text)
            self.assertIn('href="#acertos-entrada"', invalido.text)
        simulado_i = self.c.post("/analises", data=dict(self.terceira, serie="EM-1ª série", origem_acertos="simulado", acertos="30"))
        self.assertIn("Com 30 acertos na 1ª série de 2025 · simulado", simulado_i.text)
        # Pode ser referência, mas não chega à ficha como resultado de prova.
        self.assertNotIn('<input type="hidden" name="acertos" value="30"><button>Ver cursos', simulado_i.text)

    def test_edicao_ou_serie_sem_base_nao_aplica_o_numero_a_outra_prova(self):
        for troca in ({"ano": "2026"}, {"serie": "foo"}):
            resposta = self.c.post("/analises", data=dict(self.terceira, acertos="30") | troca)
            self.assertIn("A comparação ainda não está disponível", resposta.text)
            self.assertIn('role="alert"', resposta.text)
            self.assertNotIn("Com 30 acertos", resposta.text)
            self.assertNotIn("histograma-titulo", resposta.text)
            self.assertNotIn('name="acertos" value="30"', resposta.text)

    def test_cenario_pode_voltar_sem_transpor_acertos_para_88(self):
        estado = dict(coorte="regular_2026", p1=55, p2=30, origem1="observado", origem2="observado",
                      oferta_preferida="6a1ee0bdb1bc744f", q="Medicina Bauru", meta_pessoal_iii=62)
        planejamento = self.c.post("/planejar", data=estado).text
        acoes = re.findall(r'<form class="plan-distribuicao".*?</form>', planejamento, re.S)
        self.assertEqual(len(acoes), 2)
        self.assertIn('name="acertos" value="55"', acoes[0])
        self.assertIn("Seriado I de 2024", acoes[0])
        self.assertNotIn('name="acertos"', acoes[1])
        self.assertIn("Seriado II de 2025", acoes[1])
        resposta = self.c.post("/analises", data=dict(estado, ano="2025", serie="EM-2ª série",
                                retorno_analises="planejamento"))
        self.assertNotIn('class="posicoes"', resposta.text)
        retorno = re.search(r'<form class="passagem".*?/planejar#resultado".*?</form>', resposta.text, re.S).group()
        self.assertIn("Voltar ao meu cenário", retorno)
        self.assertIn('name="p1" value="55"', retorno)
        self.assertIn('name="p2" value="30"', retorno)
        self.assertIn('name="oferta_preferida" value="6a1ee0bdb1bc744f"', retorno)
        self.assertIn('name="meta_pessoal_iii" value="62"', retorno)
        self.assertNotIn("p1=55", resposta.text)
        self.assertNotIn("p2=30", resposta.text)

    def test_calculadora_historica_oferece_recorte_sem_total_bruto(self):
        resposta = self.c.post("/calculadora?modo=final", data=dict(calcular=1, p1=55, p2=56, p3=30, red=12))
        self.assertIn("Ver a distribuição dessa série em 2025", resposta.text)
        self.assertNotIn('name="acertos" value="30"', resposta.text)
        self.assertNotIn("acertos=30", resposta.text)

    def test_resultado_legado_respeita_origem_explicita(self):
        campos = dict(self.terceira, acertos=30)
        comparavel = self.c.post("/meu-resultado", data=campos)
        self.assertIn("47,45%", comparavel.text)
        simulado = self.c.post("/meu-resultado", data=dict(campos, origem_acertos="simulado"))
        self.assertIn("Seu simulado tem 90 questões", simulado.text)
        self.assertIn("Ver gráfico e tabela desta prova", simulado.text)
        self.assertNotIn("47,45%", simulado.text)
        self.assertNotIn('name="acertos" value="30"', simulado.text)

    def test_regras_oficiais_voltam_ao_recorte_sem_nota(self):
        consulta = self.c.get("/calculadora", query_string=dict(ano="2024", serie="EM-1ª série"))
        self.assertIn('/analises?ano=2024&amp;serie=EM-1%C2%AA+s%C3%A9rie#comparar', consulta.text)
        self.assertNotIn("acertos=", consulta.text)
