import unittest

from app import app
from guia import base, ITENS


class GuiaTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_filtros(self):
        self.assertEqual(len(base()), 925)
        resposta = self.c.get('/?q=medicina+bauru&uni=USP&turno=Integral')
        self.assertIn('1 oferta<', resposta.text)
        self.assertIn('78,0', resposta.text)
        self.assertIn('Nenhuma oferta', self.c.get('/?q=medicina+bauru&uni=FATEC').text)

    def test_salvos(self):
        r = self.c.get('/salvos?ids=6a1ee0bdb1bc744f,xyz,b5f089b5f840a5e8,6a1ee0bdb1bc744f')
        self.assertEqual(r.text.count('id="salvo-'), 2)
        self.assertIn('Comparação rápida', r.text)

    def test_privado(self):
        for serie, ano, n, texto in [(1, 2026, 55, '43 a 59'), (1, 2025, 0, '0 de 90'),
                                     (2, 2025, 60, 'Sem distribuição'), (3, 2026, 95, 'Confira a série')]:
            r = self.c.post('/desempenho', data=dict(serie=serie, ano=ano, n=n))
            self.assertIn(texto, r.text)
            self.assertIn('no-store', r.headers['Cache-Control'])

    def test_prepara(self):
        for indice, q in enumerate(ITENS):
            r = self.c.post('/prepara/corrigir', data=dict(item=indice, resposta=0))
            self.assertEqual(r.json['correta'], q.gabarito)
            self.assertTrue(r.json['explicacao'])
            self.assertIn('no-store', r.headers['Cache-Control'])
        for indice, escolha in [(-1, 0), (16, 2), (0, 'x'), (0, 4)]:
            self.assertEqual(self.c.post('/prepara/corrigir', data=dict(item=indice, resposta=escolha)).status_code, 400)
