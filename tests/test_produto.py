import os
from unittest import TestCase
from unittest.mock import patch

from werkzeug.datastructures import MultiDict

from app import app
from dados_planejamento import pacote_p2
from ofertas import buscar_ofertas, catalogo, identificador
from treino import RODADAS, corrigir


BAURU = "6a1ee0bdb1bc744f"
RIBEIRAO = "b5f089b5f840a5e8"


class Produto(TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_sugestoes_com_relevancia_sem_dados_do_cenario(self):
        r = self.c.post('/api/catalogo', data={'q':'medicina', 'p1':'55', 'nota':'78'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers['Cache-Control'], 'private, no-store')
        self.assertEqual(r.headers['X-Robots-Tag'], 'noindex')
        self.assertEqual(len(r.json['itens']), 5)
        self.assertTrue(r.json['itens'][0]['curso'].startswith('Medicina'))
        self.assertEqual(set(r.json['itens'][0]), {'id','curso','campus','turno','local','url'})
        self.assertEqual({identificador(o) for o in buscar_ofertas("medicina", "az")},
                         {identificador(o) for o in buscar_ofertas("medicina", "curso")})
        self.assertEqual(self.c.post('/api/catalogo', data={'q':'a'}).json['itens'], [])
        unica = self.c.post('/api/catalogo', data={'q':'Médicina BAURU'}).json
        self.assertEqual(unica['total'], 1)
        self.assertEqual(unica['itens'][0]['id'], BAURU)

    def test_favoritos_preservam_ordem_sem_duplicatas(self):
        r = self.c.post('/api/catalogo', data={'id':[RIBEIRAO,BAURU,RIBEIRAO,'x'*16]})
        self.assertEqual([o['id'] for o in r.json['itens']], [RIBEIRAO,BAURU])
        for o in r.json['itens']:
            self.assertEqual(self.c.get(o['url']).status_code, 200)
        self.assertEqual(self.c.post('/api/catalogo',data={'id':list(catalogo())[:25]}).status_code,400)
        self.assertEqual(self.c.post('/api/catalogo',data={'q':'A'*5000}).status_code,413)
        self.assertEqual(self.c.post('/api/catalogo',json={'q':'teste'}).status_code,415)

    def test_consistencia_de_todas_as_vagas(self):
        registros = pacote_p2()['catalogo.json']['vagas_por_grupo_verificadas']
        self.assertEqual(len(registros),len(catalogo()))
        self.assertEqual({r['oferta_id'] for r in registros},set(catalogo()))
        for r in registros:
            self.assertEqual((r['edicao_prova'],r['ano_ingresso'],r['semestre']), (2026,2027,1))
            total = sum(sum(c.values()) for c in r['por_reserva'].values())
            self.assertEqual(total,catalogo()[r['oferta_id']]['vagas'],r['oferta_id'])

    def test_ics_sem_dias_inventados_e_com_fim_exclusivo(self):
        r = self.c.get('/provao-2026?baixar=ingresso.ics')
        self.assertEqual(r.mimetype,'text/calendar')
        self.assertTrue(all(len(l)<=75 for l in r.data.split(b'\r\n')))
        ics = r.text.replace('\r\n ', '')
        self.assertEqual(ics.count('BEGIN:VEVENT'),7)
        self.assertEqual(ics.count('STATUS:TENTATIVE'),7)
        self.assertNotIn('recurso-gabarito@',ics)
        self.assertNotIn('chamada-semestre-2@',ics)
        self.assertIn('DTSTART;VALUE=DATE:20270210\r\nDTEND;VALUE=DATE:20270215',ics)

    def test_treino_sem_vazar_gabarito_ou_respostas(self):
        for n, respostas in enumerate(((1,2,0,3),(2,0,3,1)),1):
            self.assertNotIn('Resposta correta',self.c.get(f'/estudar?treino={n}').text)
            dados = {f'item{i}':str(v) for i,v in enumerate(respostas)}
            r = self.c.post('/estudar',data=dict(dados,treino=str(n)))
            self.assertIn('Você acertou 4 de 4',r.text)
            self.assertIn('no-store',r.headers['Cache-Control'])
            self.assertEqual(r.headers['X-Robots-Tag'],'noindex')
            self.assertEqual(r.headers['Referrer-Policy'],'no-referrer')
            dados['item1'] = '3'
            self.assertEqual(corrigir(MultiDict(dados),n)['revisar'],[RODADAS[n-1][1]])
            repetida = MultiDict(dados)
            repetida.add('item1','3')
            self.assertIsNone(corrigir(repetida,n))
        for dados in ({'treino':'1'},{'treino':'9'},{'treino':'1','item0':'99'}):
            r = self.c.post('/estudar',data=dados)
            self.assertEqual(r.status_code,400)
            self.assertNotIn('Resposta correta',r.text)

    def test_procura_da_oferta_inteira_nao_e_concorrencia_do_grupo(self):
        for ordem, valor in (("primeira", "78,0"), ("todas", "287,3")):
            url = f"/cursos-e-vagas?q=medicina+bauru&ordem={ordem}"
            self.assertIn(f'<p class="mp-procura"><strong>{valor}</strong>', self.c.get(url).text)
            self.assertNotIn('class="mp-procura"', self.c.get(url + "&grupo_vagas=A").text)

    def test_revisao_apenas_quando_valida(self):
        with patch.dict(os.environ,RENDER_GIT_COMMIT='b'*40):
            self.assertEqual(self.c.get('/').headers['X-Meu-Provao-Revision'],'b'*12)
        with patch.dict(os.environ,RENDER_GIT_COMMIT='invalida'):
            self.assertNotIn('X-Meu-Provao-Revision',self.c.get('/').headers)
