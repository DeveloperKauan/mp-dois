import unittest

from app import app
from guia import base, ITENS, alternativas


class GuiaTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_filtros(self):
        self.assertEqual(len(base()), 925)
        resposta = self.c.get('/?q=medicina+bauru&uni=USP&turno=Integral')
        self.assertIn('1 oferta<', resposta.text)
        self.assertIn('78,0', resposta.text)
        self.assertIn('Nenhuma oferta', self.c.get('/?q=medicina+bauru&uni=FATEC').text)

    def test_alternativas_e_comparacao(self):
        codigo = '6a1ee0bdb1bc744f'
        medicina = base()[codigo]
        outras = alternativas(medicina)
        self.assertEqual(len(outras), 3)
        self.assertEqual(outras[0]['cidade'], 'Ribeirão Preto')
        self.assertTrue(all(o['nome']==medicina['nome'] and o['id']!=codigo for o in outras))
        self.assertEqual([o['taxa'] for o in outras], sorted(o['taxa'] for o in outras))
        html = self.c.get('/?curso='+codigo).text
        self.assertIn('Compare outras opções',html)
        self.assertIn('Ribeirão Preto',html)
        resposta = self.c.post('/ofertas/2026/'+codigo,
                               data=dict(acao_comparacao='aplicar',comparar_id=outras[0]['id']))
        self.assertEqual(resposta.status_code,200)
        self.assertIn('id="resultado-comparacao"', resposta.text)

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

    def test_busca_prioriza_o_nome_exato(self):
        for q, nome in [('Medicina', 'Medicina'), ('ciencia de dados', 'Ciência de Dados')]:
            html = self.c.get('/', query_string={'q': q}).text
            primeiro = html.split('data-ficha href="', 1)[1].split('">', 1)[1].split('</a>', 1)[0]
            self.assertEqual(primeiro, nome)
            opcoes = self.c.post('/api/catalogo', data={'q': q}).json['itens']
            self.assertEqual(opcoes[0]['curso'].split(' (')[0], nome)

    def test_agenda_com_intervalos_e_previsoes(self):
        html = self.c.get('/agenda').text
        for mes in ('mes-2026-12', 'mes-2027-01', 'mes-2027-02'):
            self.assertIn('for="' + mes + '"', html)
        self.assertIn('href="/provao-2026#aplicacao-extra"', html)
        self.assertIn('href="#segunda-chamada"', html)
        self.assertIn('Previsões sem dia definido', html)
        self.assertIn('Junho de 2027', html)
        self.assertNotIn('href=""', html)
