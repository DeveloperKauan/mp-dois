import unittest
from tempfile import NamedTemporaryFile

import pandas as pd
from pesquisa import projecao_conjunta as p


class ProjecaoConjunta(unittest.TestCase):
    def setUp(self):
        self.d = pd.DataFrame([(40,55,30)]*2500 + [(65,55,60)]*2500 + [(1,2,3)]*16,columns=p.CAMPOS)

    def test_pareamento_casos_e_suporte(self):
        r = p.avaliar(self.d)
        self.assertEqual(r, p.avaliar(self.d.sample(frac=1, random_state=17)))
        self.assertEqual([e['resultado']['mediana'] for e in r['exemplos']],[30,60])
        self.assertGreater(r['ganho_mae'],0)
        self.assertEqual(r['n_teste_suporte_comum'],sum(c['n_teste'] for c in r['celulas']))
        self.assertGreater(r['n_teste_fora_suporte'],0)
        self.assertEqual(r['i_mais_ii']['cobertura_pct'],100)
        self.assertEqual(r['i_mais_ii']['mae_acertos'],0)

    def test_sem_ganho_e_sem_suporte(self):
        self.d['iii'] = 43
        self.assertEqual(p.avaliar(self.d)['celulas'],[])
        self.assertEqual(p.avaliar(self.d.iloc[:50])['situacao'],'sem suporte')

    def test_nao_admite_id_duplicado_acerto_invalido_ou_fonte_divergente(self):
        with self.assertRaises(ValueError):
            p.avaliar(pd.concat([self.d,self.d]))
        self.d.loc[0,'ii'] = 91
        with self.assertRaises(ValueError):
            p.avaliar(self.d)
        with NamedTemporaryFile() as f, self.assertRaisesRegex(ValueError,'SHA-256'):
            p.coorte([f.name]*3)
