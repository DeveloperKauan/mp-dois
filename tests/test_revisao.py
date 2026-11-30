import csv
import io
import unittest
from unittest.mock import patch

import app
from analises import ANOS, distribuicao, ler, itens_disciplina, itens_comparaveis, comparacao
from ofertas import catalogo, identidade, historicos


class RevisaoTest(unittest.TestCase):
    def setUp(self):
        self.c = app.app.test_client()

    def test_nove_distribuicoes_e_denominadores(self):
        for ano in ANOS:
            for serie, g in ler(ano+".json").items():
                _, hist, acumulada, n, quartis = distribuicao(ano, serie)
                self.assertEqual(n, g["completos"])
                self.assertEqual(g["elegiveis"], n)
                self.assertEqual(sum(itens_disciplina(ano, serie).values()), 90)
                itens = itens_comparaveis(ano, serie)
                self.assertFalse(any(hist[sum(itens.values())+1:]))
                self.assertEqual(quartis, tuple(sorted(quartis)))
                prova = comparacao(30, hist, acumulada, n)
                self.assertEqual(sum(p[1] for p in prova), n)
                r = self.c.get("/analises", query_string={"ano":ano,"serie":serie,"acertos":30})
                self.assertEqual(r.status_code, 200)
                self.assertIn("Com 30 acertos", r.text)
        for serie, invalida in [("EM-1ª série","soc"),("EM-2ª série","fil")]:
            for ano in ("2024","2025"):
                r = self.c.get("/analises", query_string={"ano":ano,"serie":serie,"materia":invalida,"pontos":0})
                self.assertIn("Não aplicada",r.text)
                self.assertIn("não teve questões",r.text)
        self.assertIn("0 a 88",self.c.get("/analises?ano=2025&acertos=89").text)
        self.assertIn("0 a 6 acertos em Biologia",self.c.get("/analises?ano=2025&materia=bio&pontos=7").text)

    def test_artigo_csv_e_cache(self):
        r = self.c.get('/analises/30-acertos-em-2025')
        for trecho in ('47,45%', '2,99%', '49,56%', '64.802', '310.314'):
            self.assertIn(trecho, r.text)
        r = self.c.get('/analises/30-acertos-em-2025/distribuicao.csv')
        self.assertIn('attachment',r.headers['Content-Disposition'])
        rows = list(csv.DictReader(io.StringIO(r.data.decode('utf-8-sig')), delimiter=';'))
        self.assertEqual(len(rows), 91)
        self.assertEqual(rows[30]['registros'], '9275')
        self.assertEqual(sum(int(x['registros']) for x in rows),310314)
        self.assertEqual(self.c.get(r.request.path,headers={'If-None-Match':r.headers['ETag']}).status_code,304)

    def test_rotas_de_ofertas_chamadas_preservam_contexto(self):
        codigo = next(k for k,o in catalogo().items() if 'Estatística e Ciência de Dados' in o['curso'])
        v = historicos()[identidade(catalogo()[codigo])]
        r = self.c.get('/analises', query_string={'aba':'ofertas','q':'Estatistica Sao Carlos','codigo':v['codigo'],'acertos':30})
        self.assertEqual(r.status_code,200)
        self.assertIn('codigo_chamada=',r.text)
        r = self.c.get(f'/ofertas/2026/{codigo}?q=S%C3%A3o+Carlos&acertos=30')
        self.assertIn("Abrir listas desta oferta",r.text)
        self.assertIn(v['codigo'],r.text)
        self.assertNotIn("acertos=30",r.text)
        r = self.c.get('/analises',query_string={'aba':'chamadas','oferta':'USP 55071/4','semestre':'1'})
        self.assertIn('Estatística e Ciência de Dados',r.text)
        for q in ('oferta=bbbwqq','aba=ofertas&q=bbbwqq'):
            self.assertIn('encontrada',self.c.get('/analises?'+q).text)

    def test_abas_nao_abrem_bases_que_nao_usam(self):
        with patch('analises.indice_chamadas', side_effect=AssertionError), patch('analises.indice_ofertas', side_effect=AssertionError):
            self.assertEqual(self.c.get('/analises?acertos=30').status_code,200)
        with patch('analises.indice_chamadas', side_effect=AssertionError), patch('analises.distribuicao', side_effect=AssertionError):
            self.assertEqual(self.c.get('/analises?aba=ofertas&q=USP').status_code,200)

    def test_novas_paginas_nao_publicam_notas_individuais(self):
        codigo = next(iter(catalogo()))
        for url in ('/', '/links', f'/ofertas/2026/{codigo}'):
            r = self.c.get(url)
            for referencia in ('/search_supabase', '/api/ofertas/', 'forms.gle', 'wa.me/'):
                self.assertNotIn(referencia, r.text, url)

    def test_info_principal_2026_e_estimativa_historica(self):
        r = self.c.get('/provao-2026')
        for v in ('7 dez 2026','18 jan 2027','1º semestre','Retificação do edital'):
            self.assertIn(v,r.text)
        self.assertIn('Entenda sua nota de 2026',self.c.get('/calculadora').text)
        self.assertIn('não vale para a prova de 2026',self.c.get('/calculadora?modo=final').text)
