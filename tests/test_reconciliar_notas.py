import os
import unittest
from pathlib import Path
from decimal import Decimal

from pesquisa.reconciliar_notas import TITULOS, auditar_projecao, catalogo_historico, destino, indice, nota, reconciliar


class ReconciliacaoHistorica(unittest.TestCase):
    def setUp(self):
        self.oferta = dict(ingresso=2026, semestre=1, instituicao="Instituto Fictício",
                           curso="Curso Teste", campus="Campus Central", turno="Noturno",
                           codigo="EX-01", reservas_conferem=True)
        self.relato = dict(self.oferta, nota="72,150", grupo="A", reserva="EP", semestre_aba=1)
        self.catalogo = indice([self.oferta])

    @unittest.skipUnless(os.environ.get("MP_B03_PDF"), "forneça a retificação oficial da edição 2025")
    def test_documento_historico(self):
        linhas = catalogo_historico(Path(os.environ["MP_B03_PDF"]))
        self.assertEqual(len(linhas), 394)
        self.assertEqual(sum(not r["campus"] for r in linhas), 22)
        chaves = {(r["instituicao"], r["codigo"]): r for r in linhas}
        self.assertEqual(chaves["USP", "24010/0"]["municipio"], "Bauru")
        self.assertEqual(chaves["USP", "17051/0"]["municipio"], "Ribeirão Preto")
        self.assertFalse(chaves["UNICAMP", "15"]["reservas_conferem"])

    def test_decimal_sem_reescala(self):
        self.assertEqual(nota("0,00"), Decimal(0))
        self.assertEqual(nota("72,150"), Decimal("72.150"))
        for x in [None, "", False, "20/100", "99%", "100.01", float('nan'), "9e1", "80,00.0"]:
            with self.subTest(x=x):
                self.assertIsNone(nota(x))

    def test_exato_nao_publica_nota(self):
        r = dict(self.relato, instituicao=" instituto   FICTICIO ")
        self.assertEqual(reconciliar([r,r], [self.oferta]), {"identificacao_exata_para_revisao": 2})

    def test_periodo_e_identificacao(self):
        for alteracao, esperado in [
            ({"semestre":None}, "periodo_ausente_ou_invalido"),
            ({"semestre":2}, "conflito_de_semestre"),
            ({"semestre":2, "semestre_aba":2}, "sem_catalogo_auditado"),
            ({"ingresso":2027}, "sem_catalogo_auditado"),
            ({"campus":None}, "identificacao_incompleta"),
            ({"turno":""}, "identificacao_incompleta"),
            ({"campus":"Outra cidade"}, "sem_correspondencia_literal"),
            ({"reserva":"L1"}, "recorte_nao_validado"),
            ({"grupo":""}, "recorte_nao_validado")]:
            with self.subTest(alteracao=alteracao):
                self.assertEqual(destino(dict(self.relato, **alteracao), self.catalogo), esperado)

    def test_colisao_e_quadro_com_erro(self):
        outros = indice([self.oferta, dict(self.oferta, codigo="EX-02")])
        self.assertEqual(destino(self.relato, outros), "oferta_ambigua")
        self.assertEqual(destino(self.relato, indice([dict(self.oferta, reservas_conferem=False)])),
                         "quadro_documental_divergente")
        self.assertEqual(destino(self.relato, indice([dict(self.oferta, campus=None)])), "sem_correspondencia_literal")

    def abas(self):
        return [dict(ingresso=a, aba=s, cabecalho=list(h), linhas=[]) for (a,s),h in TITULOS.items()]

    def test_triagem_sensibilidade_sem_deduplicar(self):
        abas = self.abas()
        abas[0]["linhas"] = [["A","EP","Instituto Fictício","Curso Teste",0,1]]
        linha=["Grupo A","EP","1º semestre","Curso Teste","Instituto Fictício","Campus Central","Noturno",
               70,41,52,65,14]
        # O mesmo valor final não basta; uma repetição literal tampouco identifica ninguém.
        abas[1]["linhas"] = [linha, linha, linha[:-1]+[16], linha[:5], []]
        r = auditar_projecao(abas, [self.oferta])
        self.assertEqual(r["2025"]["destinos"], {"identificacao_incompleta":1})
        self.assertEqual(r["2026"]["total"], 4)
        self.assertEqual(r["2026"]["destinos"], {"identificacao_exata_para_revisao":3,"nota_ausente_ou_invalida":1})
        self.assertEqual(r["2026"]["repeticoes_literais_excedentes"],1)
        self.assertEqual(r["2026"]["linhas_para_triagem_literal"],3)

    def test_sufixo_so_diagnostica_nao_cria_vinculo(self):
        abas = self.abas()
        linha = ["Grupo A", "EP", "1º semestre", "Curso Teste", "Instituto Fictício", "Campus Central", "Noturno", 70]
        abas[1]["linhas"] = [linha, linha[:3]+["Curso sem relação"]+linha[4:],
                             linha[:3]+["Curso Teste (Bacharelado)", linha[4], "Outro campus"]+linha[6:],
                             linha[:3]+["Curso Teste (Bacharelado)"]+linha[4:6]+["Integral", 70]]
        r = auditar_projecao(abas, [dict(self.oferta, curso="Curso Teste (Bacharelado)")])["2026"]
        self.assertEqual(r["destinos"], {"sem_correspondencia_literal":4})
        self.assertEqual(r["primeira_divergencia_literal"],
                         {"titulo_diverge_so_no_sufixo_de_grau":1, "titulo_diverge":1,
                          "unidade_diverge_apos_titulo_exato":1, "turno_diverge_apos_titulo_e_unidade_exatos":1})

    def test_rejeita_colunas_extras_e_abas_faltando(self):
        abas = self.abas()
        for erro in (abas[:-1], abas+[abas[0]]):
            with self.assertRaises(ValueError):
                auditar_projecao(erro, [])
        abas[0]["cabecalho"] += ["campo não autorizado"]
        with self.assertRaises(ValueError):
            auditar_projecao(abas, [])


if __name__ == "__main__":
    unittest.main()
