import unittest
from fractions import Fraction

from app import app
from simulacao import calcular


class SimulacaoTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.form = dict(modo='regular', p1='55', p2='53', p3='60', red='15,5')
        self.bauru = '6a1ee0bdb1bc744f'

    def post(self, **kwargs):
        response = self.client.post('/simular', data={**self.form, **kwargs})
        self.assertEqual(response.status_code, 200)
        self.assertIn('no-store', response.headers['Cache-Control'])
        return response.get_data(as_text=True)

    def test_entrada(self):
        self.assertIn('href="/simular"', self.client.get('/').text)
        self.assertIn('Medicina', self.client.get('/simular?curso=' + self.bauru).text)

    def test_regular(self):
        self.assertEqual(calcular('regular', self.form)['total'], Fraction(131, 2))
        self.assertIn('65,50', self.post())

    def test_eja(self):
        self.assertIn('60,00', self.post(modo='eja', p1='', p2='', p3='45', red='20'))

    def test_historico(self):
        self.assertIn('15,00', self.post(modo='historico', p1='90', p2='0', p3='0', red='0'))

    def test_boletim(self):
        self.assertIn('2,25 pontos abaixo', self.post(modo='boletim', nota='72,75', meta='75'))
        self.assertIn('Você atingiu a meta', self.post(modo='boletim', nota='0', meta='0'))

    def test_invalido(self):
        for item in [dict(p1=''), dict(red='21'), dict(p3='1.2'), dict(p2='91'),
                     dict(modo='boletim', nota='NaN'), dict(meta='101')]:
            with self.subTest(item=item):
                self.assertIn('role="alert"', self.post(**item))

    def test_busca_e_grupo(self):
        self.assertIn(self.bauru, self.post(acao='buscar', q='Medicina Bauru'))
        html = self.post(curso=self.bauru, grupo='B', p3='21,0')
        self.assertIn('Falta 1 acerto', html)
        self.assertIn('<th>B</th>', html)
        self.assertNotIn('<th>A</th>', html)
        self.assertIn('Comparar com outros campi', html)
        self.assertIn('Qual curso', self.post(curso='invalido'))

    def test_meta_arredonda_para_cima(self):
        for meta, esperado in [('66', 60), ('66,01', 61), ('100', None), ('0', 22)]:
            resultado = calcular('regular', dict(self.form, meta=meta), piso=22)
            self.assertEqual(dict(resultado['cenarios'])[16], esperado)
