"""O mapa do produto é HTML e o resumo da amostra falha de modo seguro."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from urllib.parse import urldefrag

import app


class InicioIntegrado(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    def test_mapa(self):
        html = self.client.get("/inicio").text
        self.assertIn('id="busca"', html)
        self.assertEqual(html.count('data-ficha '), 3)
        self.assertIn('/static/nuno-voo.svg', html)
        self.assertIn('Simular minha nota', html)
        self.assertEqual(self.client.get('/?explorar=1').text.count('data-ficha '), 12)
        for caminho in ("/", "/agenda", "/desempenho", "/salvos", "/prepara", "/dados", "/biblioteca"):
            with self.subTest(caminho=caminho):
                destino = self.client.get(caminho)
                self.assertEqual(destino.status_code, 200)
                self.assertIn('src="/static/logo-nuno.svg"', destino.text)
                self.assertIn('href="/prepara"', destino.text)

    def test_entrada_por_serie(self):
        for ano, campos, texto in (
            (2028, dict(p1="55"), "43 a 59 acertos"),
            (2027, dict(p1="55", p2="60"), "Como foi o Seriado III"),
            (2026, dict(p3="45"), "Acompanhar boletim e chamadas"),
        ):
            with self.subTest(ano=ano):
                r = self.client.post("/planejar", data=dict(inicio=1, coorte=f"regular_{ano}", **campos))
                self.assertEqual(r.status_code, 200)
                self.assertIn("no-store", r.headers["Cache-Control"])
                self.assertIn("noindex", r.headers["X-Robots-Tag"])
                self.assertIn(texto, r.text)

    def test_nao_projetar_etapa_anterior(self):
        r = self.client.post("/planejar", data=dict(inicio=1, coorte="regular_2026", p1="55", p3="40"))
        self.assertIn("Acompanhar boletim e chamadas", r.text)
        self.assertNotIn("Como foi o Seriado II", r.text)

    def test_estado_da_coleta(self):
        with patch.dict(app.app.config, PROVAO_RELATOS_SEGREDO=b"A" * 32):
            with patch.dict(app.app.extensions, relatos_armazenamento_verificado=None):
                self.assertIn("A coleta de notas está pausada", self.client.get("/").text)
            with patch.dict(app.app.extensions, relatos_armazenamento_verificado=object()):
                self.assertIn("relato voluntário", self.client.get("/").text)
                self.assertNotIn("A coleta de notas está pausada", self.client.get("/").text)

    def test_vazio_nao_e_zero(self):
        entrada = dict(coorte="regular_2028", inicio=1)
        erro = "Informe os acertos de pelo menos uma das provas."
        self.assertIn(erro, self.client.post("/planejar", data=entrada).text)
        self.assertNotIn(erro, self.client.post("/planejar", data=dict(entrada, p1="0")).text)

    def test_apenas_faixas_de_boletim(self):
        painel = app.faixas_inicio()
        self.assertEqual(painel["n"], 173)
        self.assertEqual([f["n"] for f in painel["faixas"]], [13, 57, 78, 25])
        for f in painel["faixas"]:
            self.assertEqual(set(f), {"de", "ate", "n"})

    def test_nao_mostrar_base_incompleta(self):
        for defeito in ("ano", "intervalo", "fim", "total", "pequeno", "ausente"):
            with self.subTest(defeito=defeito):
                copia = deepcopy(app.ler("notas_relatadas_faixas.json"))
                notas = copia["boletim_relatos"]
                linhas = notas["faixas"]
                if defeito == "ano":
                    copia["edicao_prova"] = 2024
                elif defeito == "intervalo":
                    linhas[1]["de"] += 1
                elif defeito == "fim":
                    linhas[-1]["ate"] = 99
                elif defeito == "total":
                    notas["n"] += 1
                elif defeito == "pequeno":
                    linhas[0]["n"] = 9
                    notas["n"] = sum(f["n"] for f in linhas)
                else:
                    del copia["boletim_relatos"]
                with patch.object(app, "ler", return_value=copia):
                    self.assertIsNone(app.faixas_inicio())

    def test_apresentacao_separada_do_painel(self):
        for url in ('/', '/?utm_source=escola'):
            html = self.client.get(url).text
            self.assertIn('href="/inicio"', html)
            self.assertIn('id="simulador"', html)
            self.assertIn('action="/simular"', html)
            self.assertNotIn('data-ficha ', html)
            for ancora in ('conteudo', 'mapa', 'cursos', 'monitoria', 'comunidade', 'duvidas'):
                self.assertEqual(html.count(f'id="{ancora}"'), 1)
        painel = self.client.get('/inicio').text
        self.assertNotIn('landing.js', painel)
        self.assertIn('href="/salvos"', painel)

    def test_exemplo_usa_os_mesmos_pesos_e_resultado_do_simulador(self):
        from html.parser import HTMLParser

        campos = {}

        class Controles(HTMLParser):
            def handle_starttag(self, tag, attrs):
                dados = dict(attrs)
                if tag == 'input' and dados.get('type') == 'range':
                    campos[dados['name']] = dados

        html = self.client.get('/').text
        Controles().feed(html)
        self.assertEqual(set(campos), {'p1', 'p2', 'p3', 'red'})
        valores = {k: c['value'] for k, c in campos.items()}
        conta = sum(int(c['value']) * int(c['data-peso']) / int(c['max']) for c in campos.values())
        nota = f'{conta:.2f}'.replace('.', ',')
        self.assertIn(nota, html)
        resultado = self.client.post('/simular', data=dict(valores, modo='regular'))
        self.assertIn(nota, resultado.text)
        self.assertIn('no-store', resultado.headers['Cache-Control'])

    def test_atalhos_de_cursos_anteriores(self):
        for url in ('/?explorar=1', '/?q=Bauru', '/?uni=USP', '/?turno=Integral', '/?p=2'):
            html = self.client.get(url).text
            self.assertIn('id="busca"', html)
            self.assertNotIn('landing.js', html)
        for codigo in ('6a1ee0bdb1bc744f', 'b5f089b5f840a5e8'):
            self.assertIn(codigo, self.client.get('/').text)
            ficha = self.client.get('/?curso=' + codigo).text
            self.assertIn('id="ficha" open', ficha)
            self.assertIn('/simular?curso=' + codigo, ficha)
