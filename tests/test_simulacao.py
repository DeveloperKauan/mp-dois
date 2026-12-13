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

    def test_meta_sem_inventar_resultado_da_terceira_serie(self):
        valores = dict(p1='55', p2='53', meta='66,01')
        resultado = calcular('meta', valores)
        self.assertIsNone(resultado['total'])
        self.assertEqual(resultado['exemplo'], (16, 61))
        self.assertEqual(resultado['teto'], 80)
        html = self.post(modo='meta', p3='', red='', meta='66,01')
        self.assertIn('Uma combinação possível', html)
        self.assertNotIn('Você atingiu', html)
        self.assertIn('80,00', self.post(modo='meta', meta='82'))
        self.assertIn('role="alert"', self.post(modo='meta', meta=''))

    def test_meta_respeita_minimo_do_curso(self):
        html = self.post(modo='meta', p3='', red='', curso=self.bauru, meta='30', grupo='B')
        self.assertIn('22 acertos da USP', html)
        self.assertIn('2 vagas iniciais de 9', html)
        self.assertIn('<strong>22</strong> acertos', html)

    def test_diferenca_em_acertos(self):
        self.assertIn('1 acerto a mais', self.post(meta='65,51'))
        self.assertIn('3 acertos a mais', self.post(meta='66,5'))
        self.assertNotIn('0,00 pontos abaixo', self.post(meta='65,501'))

    def test_paginacao_mantem_nota_e_grupo(self):
        html = self.post(acao='buscar', q='Engenharia', grupo='C')
        self.assertIn('name="pagina" value="2"', html)
        seguinte = self.post(pagina='2', q='Engenharia', grupo='C')
        self.assertIn('name="pagina" value="1"', seguinte)
        self.assertIn('65,50', seguinte)
        self.assertIn('name="grupo" value="C"', seguinte)

    def test_acertos_preservados_na_edicao_correta(self):
        for ano, modo in [(2026, 'regular'), (2025, 'historico')]:
            html = self.client.post('/desempenho?curso=' + self.bauru,
                                    data=dict(serie=3, ano=ano, n=52)).text
            formulario = html.split('action="/simular">')[1].split('</form>')[0]
            self.assertIn('name="p3" value="52"', formulario)
            self.assertIn('name="modo" value="' + modo + '"', formulario)
            self.assertIn(self.bauru, formulario)
