import unittest

from app import app
from analises import ler

class CalculadoraTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_meta_mostra_dois_caminhos_possiveis_ou_limite(self):
        from calculadora import cenarios_meta
        pesos = (15, 25, 35, 25)
        caminhos = cenarios_meta(75, (55, 56, 69, 16), pesos)
        self.assertEqual(len(caminhos), 2)
        self.assertLess(caminhos[0][0], caminhos[1][0])
        self.assertGreater(caminhos[0][1], caminhos[1][1])
        for acertos, redacao in caminhos:
            self.assertGreaterEqual((55*15 + 56*25 + acertos*35)/90 + redacao*25/20, 75)
        self.assertEqual(cenarios_meta(100, (0, 0, 0, 0), pesos), [])
        self.assertEqual(cenarios_meta(100, (90, 90, 0, 0), pesos), [(90, 20)])

    def test_escala_e_entrada_decimal(self):
        for red, total in [('20','100,0'),('16,5','95,6')]:
            r = self.c.get('/calculadora',query_string=dict(calcular=1,p1=90,p2=90,p3=90,red=red))
            self.assertIn(total+' de 100',r.get_data(as_text=True))
        for valor in ('91','1.5','nan',''):
            r=self.c.get('/calculadora',query_string=dict(calcular=1,p1=valor,p2=90,p3=90,red=20))
            self.assertIn('role="alert"',r.get_data(as_text=True))

    def test_faixas_comparaveis_e_limites(self):
        from calculadora import faixa_da_nota
        dados = ler("notas_relatadas_faixas.json")
        self.assertEqual((dados["edicao_prova"], dados["ano_ingresso"]), (2025, 2026))
        for nome, total in (("boletim_relatos", 173), ("calculo_estimativas", 126)):
            serie = dados[nome]
            self.assertEqual(sum(f["n"] for f in serie["faixas"]), total)
            self.assertTrue(all(f["n"] >= 10 for f in serie["faixas"]))
            pares = zip(serie["faixas"], serie["faixas"][1:])
            self.assertTrue(all(a["ate"] == b["de"] for a,b in pares))
        faixas = dados["calculo_estimativas"]["faixas"]
        self.assertEqual([faixa_da_nota(v, faixas) for v in (0, 69.9, 70, 80, 100)], [0, 0, 1, 2, 2])
        r = self.c.get("/calculadora", query_string=dict(modo="final", calcular=1, p1=66, p2=67, p3=68, red=15))
        self.assertEqual(r.text.count('class="faixa-nota faixa-nota-sua"'), 1)
        self.assertIn("126 relatos", r.text)
        self.assertIn("173 relatos", r.text)
        self.assertIn('name="faixa_simulada" value="70-80"', r.text)
        from ofertas import catalogo
        codigo = next(iter(catalogo()))
        ficha = self.c.get(f"/ofertas/2026/{codigo}?faixa_simulada=70-80")
        self.assertIn("Sua simulação: 70 a menos de 80", ficha.text)
        self.assertNotIn("Sua simulação:", self.c.get(f"/ofertas/2026/{codigo}?faixa_simulada=70-99").text)
        self.assertNotIn("faixa-nota-sua", self.c.get("/calculadora?modo=final").text)
        self.assertNotIn("notas de boletim informada", self.c.get("/calculadora").text)

    def test_edital_2026_distingue_pesos_e_minimo(self):
        from calculadora import PESOS_2026, AREAS_2026
        self.assertEqual([n for _,n in PESOS_2026["regular"]], [25,25,30,20])
        self.assertEqual([n for _,n in PESOS_2026["eja"]], [80,20])
        self.assertEqual(AREAS_2026["exatas"][1], (1,3,1,2,1))
        def abrir(**q):
            return self.c.get("/calculadora", query_string=q)
        self.assertIn("abaixo do mínimo de 22", abrir(instituicao_minimo="usp",acertos_iii=21).text)
        self.assertIn("atingiu o mínimo de 22", abrir(instituicao_minimo="usp",acertos_iii=22).text)
        self.assertIn("não fixa mínimo", abrir(instituicao_minimo="fatec",acertos_iii=21).text)
        self.assertIn("regime exclusivo da EJA", abrir(regime="eja",area="biologicas").text)
        self.assertIn("trajetória não está coberta", abrir(regime="outro").text)
        self.assertIn('role="alert"', abrir(instituicao_minimo="usp",acertos_iii=91).text)
        areas = dict(ling_iii=10,mat_iii=5,hum_iii=5,nat_iii=2)
        self.assertIn("22 acertos de 90", abrir(**areas).text)
        self.assertIn("abaixo do mínimo", abrir(**{**areas, "nat_iii": 1}, instituicao_minimo="usp").text)
        self.assertIn("difere da soma", abrir(**areas,acertos_iii=20).text)
        self.assertIn('role="alert"', abrir(ling_iii=25,mat_iii=1,hum_iii=1,nat_iii=1).text)

    def test_previsao_com_e_sem_suporte(self):
        for serie in ('1','2'):
            for pontos in (30,90):
                r=self.c.get('/calculadora',query_string=dict(calcular=1,modo='proxima',serie=serie,acertos=pontos))
                msg='em cada 100' if str(pontos) in ler('previsao.json')[serie]['pontos'] else 'Poucos estudantes'
                self.assertIn(msg,r.get_data(as_text=True))

    def test_atalhos_presentes_nas_paginas(self):
        for url in ('/','/vestibulares','/blog','/formulario','/links','/redacoes','/sobre','/visualizador_pdf','/analises','/cartilhas'):
            self.assertIn('Navegação principal',self.c.get(url, follow_redirects=True).get_data(as_text=True),url)
