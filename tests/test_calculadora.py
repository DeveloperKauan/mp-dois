import unittest

from app import app
from analises import ler

class CalculadoraTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_escala_e_entrada_decimal(self):
        for red, total in [('20','100,0'),('16,5','95,6')]:
            r = self.c.get('/calculadora',query_string=dict(calcular=1,p1=90,p2=90,p3=90,red=red))
            self.assertIn(total+' de 100',r.get_data(as_text=True))
        for valor in ('91','1.5','nan',''):
            r=self.c.get('/calculadora',query_string=dict(calcular=1,p1=valor,p2=90,p3=90,red=20))
            self.assertIn('role="alert"',r.get_data(as_text=True))

    def test_previsao_com_e_sem_suporte(self):
        for serie in ('1','2'):
            for pontos in (30,90):
                r=self.c.get('/calculadora',query_string=dict(calcular=1,modo='proxima',serie=serie,acertos=pontos))
                msg='em cada 100' if str(pontos) in ler('previsao.json')[serie]['pontos'] else 'Poucos estudantes'
                self.assertIn(msg,r.get_data(as_text=True))

    def test_atalhos_presentes_nas_paginas(self):
        for url in ('/','/vestibulares','/blog','/formulario','/links','/redacoes','/sobre','/visualizador_pdf','/analises','/cartilhas'):
            self.assertIn('Ferramentas do estudante',self.c.get(url).get_data(as_text=True),url)
