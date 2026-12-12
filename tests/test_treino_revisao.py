from unittest import TestCase
from unittest.mock import patch

from app import app
from treino import REVISAO, RODADAS


class RevisaoTest(TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_questoes_autorais_e_resultados(self):
        enunciados = {q.enunciado for conjunto in RODADAS + REVISAO for q in conjunto}
        self.assertEqual(len(enunciados), 16)
        for bloco, esperado in zip(REVISAO, [
            ("210", "Apresentar uma razão.", "48 km/h", "100 m"),
            ("R$ 120", "Mesmo que a pintura custe pouco.", "24 km/h", "1 para 300.000"),
        ]):
            self.assertEqual(tuple(q.alternativas[q.gabarito] for q in bloco), esperado)
            self.assertTrue(all(len(set(q.alternativas)) == 4 and q.tarefa and q.explicacao for q in bloco))

    def test_selecao_correcao_e_privacidade(self):
        for n, bloco in enumerate(REVISAO, 1):
            for mascara in range(1, 16):
                qs = [q for i, q in enumerate(bloco) if mascara & (1 << i)]
                dados = dict(revisao=str(n), tema=[q.disciplina for q in qs])
                r = self.c.post('/estudar', data=dados)
                self.assertEqual(r.status_code, 200)
                self.assertNotIn('Resposta correta', r.text)
                for q in bloco:
                    self.assertEqual(q.enunciado in r.text, q in qs)
                    self.assertNotIn(q.explicacao, r.text)
                dados.update({f'item{i}': str(q.gabarito) for i, q in enumerate(qs)})
                r = self.c.post('/estudar', data=dict(dados, corrigir='1'))
                self.assertEqual(r.status_code, 200)
                self.assertIn(f'Você acertou {len(qs)} de {len(qs)}', r.text)
                self.assertIn('no-store', r.headers['Cache-Control'])
                self.assertEqual(r.headers['X-Robots-Tag'], 'noindex')
                self.assertEqual(r.headers['Referrer-Policy'], 'no-referrer')
                for q in qs:
                    self.assertIn(q.explicacao, r.text)

    def test_entrada_ambigua_ou_incompleta(self):
        for caso in [dict(tema=['fisica', 'fisica']), dict(revisao=['1', '2']),
                     dict(tema='marcador-invalido'), dict(revisao='3'), dict(corrigir='1'),
                     dict(corrigir='1', item0=['0', '1']), dict(item0='1'), dict(corrigir='1', item0='4')]:
            dados = dict(revisao='1', tema='fisica')
            dados.update(caso)
            r = self.c.post('/estudar', data=dados)
            self.assertEqual(r.status_code, 400)
            self.assertNotIn('Resposta correta', r.text)
            self.assertNotIn('marcador-invalido', r.text)

    def test_contagem_nao_contem_perguntas_respostas_ou_temas(self):
        with patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=True):
            with self.assertLogs('meuprovao.contagens', 'INFO') as logs:
                self.c.post('/estudar', data=dict(revisao='1', tema='fisica', corrigir='1', item0='1'))
                self.c.get('/provao-2026?baixar=ingresso.ics')
                self.c.get('/cursos-e-vagas?aba=chamadas')
            self.assertEqual([l.split('evento=')[-1] for l in logs.output], [
                'treino_corrigido modo=revisao', 'agenda_consultada modo=arquivo',
                'chamadas_consultadas modo=geral'])
