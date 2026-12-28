"""A conta por matéria, no servidor e no navegador. Edital de 2026: 25, 25, 30 e 20 pontos."""
from fractions import Fraction
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import unittest

from app import app
import nota
from regras_provao import regra_informativa_2026

RAIZ = Path(__file__).resolve().parents[1]
CHEIA = {serie: ("materias", dict(itens)) for serie, itens in nota.ITENS.items()}
PSICOLOGIA_USP = "c1b4f548dfc53212"


def formulario(**troca):
    dados = {f"s{serie}_{materia}": n for serie, itens in nota.ITENS.items() for materia, n in itens.items()}
    return {**dados, "s1_modo": "materias", "s2_modo": "materias", "s3_modo": "materias", "red": "20", **troca}


class ContaTest(unittest.TestCase):
    def test_edital_de_2026(self):
        composicoes, areas, piso = regra_informativa_2026()
        self.assertEqual([n for _, n in composicoes["regular"]], [25, 25, 30, 20])
        self.assertEqual([n for _, n in composicoes["eja"]], [80, 20])
        # Linguagens, Matemática, Humanas, Natureza e Redação.
        self.assertEqual({a: pesos for a, (_, pesos) in areas.items()},
                         {"humanas": (2, 1, 2, 1, 2), "exatas": (1, 3, 1, 2, 1), "biologicas": (2, 1, 1, 3, 1)})
        self.assertEqual((piso["minimo"], set(piso["instituicoes"])), (22, {"USP", "UNESP", "UNICAMP"}))

    def test_cada_serie_tem_noventa_questoes(self):
        for serie, itens in nota.ITENS.items():
            self.assertEqual(sum(itens.values()), 90, serie)
        self.assertEqual({m for itens in nota.ITENS.values() for m in itens}, set(nota.MATERIAS))

    def test_acertar_tudo_da_cem_em_qualquer_area_e_regime(self):
        for area in (None, "humanas", "exatas", "biologicas"):
            r = nota.calcular(CHEIA, Fraction(20), "regular", area)
            self.assertEqual((r["garantidos"], r["aberto"], r["completa"]), (100, 0, True), area)
            eja = nota.calcular({3: CHEIA[3]}, Fraction(20), "eja", area)
            self.assertEqual((eja["garantidos"], len(eja["etapas"])), (100, 2), area)

    def test_materia_muda_o_valor_so_na_terceira_serie(self):
        so_matematica = {m: n if m == "mat" else 0 for m, n in nota.ITENS[3].items()}
        so_natureza = {m: n if m in ("bio", "fis", "qui") else 0 for m, n in nota.ITENS[3].items()}
        por_area = {a: nota.pontos_serie(3, so_matematica, area=a) for a in ("exatas", "humanas", "biologicas")}
        # Peso 3 de 7 em Exatas, 1 de 6 em Humanas e 1 de 7 em Biológicas, sobre 30 pontos.
        self.assertEqual(por_area, {"exatas": Fraction(90, 7), "humanas": 5, "biologicas": Fraction(30, 7)})
        self.assertEqual(nota.pontos_serie(3, so_natureza, area="biologicas"), Fraction(90, 7))
        self.assertEqual({nota.pontos_serie(1, {"mat": 18}, area=a) for a in (None, "exatas", "humanas")}, {5})

    def test_o_cartao_da_pagina_inicial_diz_o_mesmo_que_a_calculadora(self):
        prova, c = nota.cartao(), app.test_client()
        questoes, um = nota.ITENS[3]["lp"], {"lp": 1}
        self.assertEqual((prova["campo"], prova["questoes"]), ("s3_lp", questoes))
        self.assertAlmostEqual(prova["valor"], float(nota.pontos_serie(3, um)))
        self.assertEqual(nota.pontos_serie(3, {"lp": prova["por_ponto"]}), 1)
        cartao = re.search(r'(?s)<div class="cartao .*?</p>', c.get("/").text).group()
        self.assertEqual(len(re.findall(r'type="radio" name="cartao"', cartao)), questoes)
        self.assertIn(f'data-campo="s3_lp" data-valor="{prova["valor"]}"', cartao)
        # O campo que recebe o que foi marcado ali aceita até a última bolha.
        self.assertRegex(c.get("/calculadora").text, rf'name="s3_lp"[^>]*data-max="{questoes}"')
        # O peso do curso muda essa conta. O cartão avisa.
        self.assertNotEqual(nota.pontos_serie(3, um), nota.pontos_serie(3, um, area="exatas"))
        self.assertIn("sem o peso do curso", cartao)

    def test_serie_que_falta_fica_em_aberto_e_nao_vira_zero(self):
        r = nota.calcular({1: ("total", 52), 2: ("total", 58)}, None)
        self.assertEqual(r["garantidos"], Fraction(110 * 25, 90))
        self.assertEqual((r["aberto"], r["completa"]), (50, False))
        self.assertEqual([e["pontos"] is None for e in r["etapas"]], [False, False, True, True])

    def test_meta_diz_quanto_falta(self):
        r = nota.calcular({1: ("total", 45), 2: ("total", 45)}, None, meta=60)
        self.assertEqual((r["meta"]["falta"], r["meta"]["possivel"], r["meta"]["alcancada"]), (35, True, False))
        self.assertFalse(nota.calcular({1: ("total", 0), 2: ("total", 0)}, None, meta=60)["meta"]["possivel"])
        self.assertTrue(nota.calcular(CHEIA, 20, meta=60)["meta"]["alcancada"])

    @unittest.skipUnless(shutil.which("node"), "precisa do Node para rodar a conta do navegador")
    def test_navegador_e_servidor_dao_a_mesma_nota(self):
        sorte, casos, esperado = random.Random(7), [], []
        for _ in range(300):
            regime, area = sorte.choice(["regular", "eja"]), sorte.choice([None, "humanas", "exatas", "biologicas"])
            series = {}
            for serie, itens in nota.ITENS.items():
                tipo = sorte.choice("mtp")
                series[serie] = (None if tipo == "p" else sorte.randint(0, 90) if tipo == "t"
                                 else {m: sorte.randint(0, n) for m, n in itens.items()})
            redacao = sorte.choice([None, sorte.randint(0, 40) / 2])
            casos.append((series, redacao, regime, area))
            r = nota.calcular({s: ("x", a) for s, a in series.items()}, redacao, regime, area)
            esperado.append((float(r["garantidos"]), float(r["aberto"])))
        programa = ("const {Nota}=require(process.argv[1]);const {c,casos}=JSON.parse(require('fs').readFileSync(0));"
                    "console.log(JSON.stringify(casos.map(([s,r,g,a])=>{const x=Nota.calcular(c,s,r,g,a);"
                    "return [x.garantidos,x.aberto]})))")
        saida = subprocess.run(["node", "-e", programa, str(RAIZ / "static/mp/nota.js")], text=True, check=True,
                               input=json.dumps(dict(c=nota.contrato(), casos=casos)), capture_output=True).stdout
        for daqui, de_la in zip(esperado, json.loads(saida), strict=True):
            self.assertAlmostEqual(daqui[0], de_la[0], places=9)
            self.assertAlmostEqual(daqui[1], de_la[1], places=9)


class PaginaDaCalculadoraTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_sem_javascript_o_formulario_soma_tudo(self):
        r = self.c.post("/calculadora", data=formulario())
        self.assertEqual(r.status_code, 200)
        self.assertIn("100,0", r.text.split('id="resultado"', 1)[1].split("</section>", 1)[0])

    def test_nota_so_no_corpo_e_nunca_guardada(self):
        r = self.c.post("/calculadora", data=formulario(s1_lp="7", red="13,5"))
        self.assertEqual(r.headers["Cache-Control"], "private, no-store")
        self.assertEqual(r.headers["Referrer-Policy"], "no-referrer")
        self.assertEqual(r.headers["X-Robots-Tag"], "noindex")
        # Nota digitada no endereço não preenche nada e não é indexada.
        pelo_endereco = self.c.get("/calculadora?s1_lp=7&red=13,5&p1=55")
        self.assertNotRegex(pelo_endereco.text, r'name="s1_lp"[^>]*value="7"')
        self.assertNotRegex(pelo_endereco.text, r'name="red"[^>]*value="13,5"')
        self.assertEqual(pelo_endereco.headers["X-Robots-Tag"], "noindex")

    def test_erro_aponta_a_materia_e_conserva_o_que_foi_digitado(self):
        for troca, aviso in (({"s2_mat": "19"}, "Matemática, 2ª série: use de 0 a 18 acertos."),
                             ({"s3_modo": "total", "s3_total": "91"}, "3ª série: use um total de 0 a 90 acertos."),
                             ({"red": "20,5"}, "Redação: use uma nota de 0 a 20."),
                             ({"s1_lp": "1e1"}, "Português, 1ª série: use de 0 a 18 acertos.")):
            with self.subTest(aviso=aviso):
                r = self.c.post("/calculadora", data=formulario(**troca))
                self.assertEqual(r.status_code, 400)
                self.assertIn('role="alert"', r.text)
                self.assertIn(aviso, r.text)
                self.assertRegex(r.text, r'name="s1_li"[^>]*value="6"')
        vazia = self.c.post("/calculadora", data={})
        self.assertEqual(vazia.status_code, 400)
        self.assertIn("Preencha os acertos de pelo menos uma prova.", vazia.text)

    def test_avisa_o_minimo_so_onde_ele_existe(self):
        from disputa import cursos
        fatec = next(i for i, o in cursos().items() if o["escola"] == "FATEC")
        for curso, acertos, avisa in ((PSICOLOGIA_USP, 21, True), (PSICOLOGIA_USP, 22, False), (fatec, 21, False), ("", 21, True)):
            with self.subTest(curso=curso, acertos=acertos):
                r = self.c.post("/calculadora", data=formulario(curso=curso, s3_modo="total", s3_total=str(acertos)))
                aviso = re.search(r'<p class="nota nota-alerta" data-minimo( hidden)?>(.*?)</p>', r.text, re.S)
                self.assertEqual(aviso.group(1) is None, avisa)
                self.assertIn("22 acertos", aviso.group(2))

    def test_diz_que_e_estimativa_e_nao_promete_vaga(self):
        html = self.c.get("/calculadora").text
        self.assertIn("estimativa", html.casefold())
        self.assertNotRegex(html.casefold(), r"nota de corte é|você passou|garantid[ao] a vaga")

    def test_enderecos_antigos_levam_curso_e_ano_mas_nunca_nota(self):
        for metodo in ("get", "post"):
            dados = dict(coorte="regular_2027", oferta_preferida=PSICOLOGIA_USP, p1="61", nota="78")
            r = getattr(self.c, metodo)("/planejar", **{"query_string" if metodo == "get" else "data": dados})
            self.assertEqual(r.status_code, 302 if metodo == "get" else 303)
            self.assertIn(f"curso={PSICOLOGIA_USP}", r.location)
            self.assertIn("conclusao=2027", r.location)
            self.assertNotRegex(r.location, r"61|78")


if __name__ == "__main__":
    unittest.main()
