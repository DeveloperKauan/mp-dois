"""Candidatos por vaga: busca, filtros, página de cada curso e as listas de 2026."""
from collections import Counter
import re
import unittest

from app import app
from analises import chamadas, ler
from chamadas import panorama as panorama_das_listas
from cursos_pagina import PARADAS, POR_PAGINA, SEM_FILTROS, barras, procurar, quis_dizer, vagas_do_grupo
from dados_planejamento import pacote_p2
import disputa
from guia import base
from ofertas import buscar_ofertas, catalogo, identificador

MEDICINA_BAURU = "6a1ee0bdb1bc744f"
PSICOLOGIA_USP = "c1b4f548dfc53212"
SEM_FILA = "7f57880030be7d83"  # menos de uma pessoa por vaga
LISTADO = r'<li class="curso"[^>]* data-id="([0-9a-f]{16})"'


class ProcuraTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def filtrar(self, **campos):
        return procurar({**SEM_FILTROS, **campos})

    def test_numero_por_vaga_vem_da_primeira_opcao_do_aluno_on(self):
        ofertas = {identificador(o): o for o in ler("ofertas.json")["ofertas"]}
        self.assertEqual(len(ofertas), 925)
        self.assertEqual(set(disputa.cursos()), set(ofertas))
        for codigo, curso in disputa.cursos().items():
            self.assertAlmostEqual(curso["taxa"], ofertas[codigo]["opcoes"][0] / ofertas[codigo]["vagas"], places=9)
        self.assertAlmostEqual(disputa.cursos()[MEDICINA_BAURU]["taxa"], 78, places=1)

    def test_lista_comeca_pelos_mais_disputados_e_pagina(self):
        r = self.c.get("/cursos-e-vagas")
        ids = re.findall(LISTADO, r.text)
        self.assertEqual(len(ids), POR_PAGINA)
        self.assertEqual(ids, [o["id"] for o in self.filtrar()[:POR_PAGINA]])
        taxas = [disputa.cursos()[i]["taxa"] for i in ids]
        self.assertEqual(taxas, sorted(taxas, reverse=True))
        ultima = re.findall(LISTADO, self.c.get("/cursos-e-vagas?p=9999").text)
        self.assertEqual(len(ultima), 925 % POR_PAGINA)
        self.assertFalse(set(ids) & set(ultima))
        self.assertEqual(re.findall(LISTADO, self.c.get("/cursos-e-vagas?p=zero").text), ids)

    def test_filtros_combinam_e_cada_curso_cumpre_todos(self):
        lista = self.filtrar(uni="USP", area="biologicas", turno="Integral")
        self.assertTrue(lista)
        self.assertTrue(all((o["escola"], o["area"], o["periodo"]) == ("USP", "biologicas", "Integral") for o in lista))
        por_escola = sum(len(self.filtrar(uni=u)) for u in ("USP", "UNICAMP", "UNESP", "FATEC"))
        self.assertEqual(por_escola, 925)
        r = self.c.get("/cursos-e-vagas?q=medicina+bauru&uni=USP&turno=Integral")
        self.assertEqual(re.findall(LISTADO, r.text), [MEDICINA_BAURU])
        self.assertIn("78", r.text)

    def test_regua_conta_todos_os_cursos_uma_vez(self):
        self.assertEqual(sum(barras(disputa.cursos().values())), 925)
        ate = f"{PARADAS[3]:g}"
        r = self.c.get(f"/cursos-e-vagas?ate={ate}")
        self.assertTrue(all(disputa.cursos()[i]["taxa"] <= float(ate) + .05 for i in re.findall(LISTADO, r.text)))

    def test_busca_aceita_acento_sigla_e_erro_de_digitacao(self):
        for q, nome in (("Medicina", "Medicina"), ("ciencia de dados", "Ciência de Dados")):
            self.assertEqual(self.c.post("/api/catalogo", data={"q": q}).json["itens"][0]["curso"].split(" (")[0], nome)
        esperadas = {"9c22090c6a869f08", "6f311c6eef99593f"}
        for q in ("InovaSaúde", "Inova Saúde", "Fatec InovaSaúde Barueri"):
            self.assertEqual({identificador(o) for o in buscar_ofertas(q)}, esperadas, q)
        self.assertEqual(quis_dizer("psicolgia"), "psicologia")
        self.assertIsNone(quis_dizer("xyzxyzxyz"))
        r = self.c.get("/cursos-e-vagas?q=psicolgia")
        self.assertEqual(r.status_code, 200)
        self.assertIn("q=psicologia", r.text)

    def test_vagas_por_grupo_somam_o_curso_e_nao_viram_concorrencia_do_grupo(self):
        registros = pacote_p2()["catalogo.json"]["vagas_por_grupo_verificadas"]
        self.assertEqual(sorted(r["oferta_id"] for r in registros), sorted(catalogo()))
        self.assertEqual({(r["edicao_prova"], r["ano_ingresso"], r["semestre"]) for r in registros}, {(2026, 2027, 1)})
        for curso in disputa.cursos().values():
            self.assertEqual(sum(vagas_do_grupo(curso, g)["total"] for g in "ABC"), curso["vagas"], curso["id"])
        self.assertEqual([vagas_do_grupo(disputa.cursos()[MEDICINA_BAURU], g) for g in "ABC"],
                         [dict(total=5, ppi=2), dict(total=2, ppi=1), dict(total=2, ppi=1)])
        # Com um grupo escolhido, o número por vaga continua sendo o do curso inteiro.
        r = self.c.get("/cursos-e-vagas?q=medicina+bauru&grupo_vagas=B")
        self.assertEqual(re.findall(LISTADO, r.text), [MEDICINA_BAURU])
        self.assertIn("78", r.text)
        for curso in self.filtrar(grupo_vagas="C"):
            self.assertGreater(vagas_do_grupo(curso, "C")["total"], 0)

    def test_filtros_do_site_antigo_viram_os_de_agora(self):
        r = self.c.get("/cursos-e-vagas?q=medicina+bauru&ordem=primeira&grupo_vagas=B&turno_filtro=Integral")
        self.assertEqual(r.status_code, 302)
        for trecho in ("q=medicina+bauru", "turno=Integral", "grupo_vagas=B"):
            self.assertIn(trecho, r.location)
        self.assertEqual(self.c.get("/analises?aba=ofertas&q=medicina").location, "/cursos-e-vagas?q=medicina")

    def test_mapa_do_navegador_tem_os_mesmos_cursos(self):
        r = self.c.get("/cursos-e-vagas/mapa.json")
        self.assertEqual({linha[0] for linha in r.json}, set(base()))
        self.assertEqual(self.c.get("/cursos-e-vagas/mapa.json", headers={"If-None-Match": r.headers["ETag"]}).status_code, 304)
        self.assertNotIn("nota", r.text)


class SugestoesTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_resposta_curta_sem_eco_do_que_foi_enviado(self):
        r = self.c.post("/api/catalogo", data={"q": "medicina", "p1": "55", "nota": "78"})
        self.assertEqual(r.headers["Cache-Control"], "private, no-store")
        self.assertEqual(r.headers["X-Robots-Tag"], "noindex")
        self.assertEqual(len(r.json["itens"]), 5)
        self.assertEqual(set(r.json["itens"][0]), {"id", "curso", "campus", "turno", "local", "url"})
        completa = self.c.post("/api/catalogo", data={"q": "medicina", "detalhes": "disputa"}).json["itens"]
        self.assertEqual(len(completa), 6)
        self.assertLessEqual({"nome", "lugar", "taxa", "frase", "area", "escola"}, completa[0].keys())
        self.assertEqual(self.c.post("/api/catalogo", data={"q": "a"}).json["itens"], [])
        self.assertEqual(self.c.post("/api/catalogo", data={"q": "Médicina BAURU"}).json["itens"][0]["id"], MEDICINA_BAURU)

    def test_cursos_salvos_voltam_na_ordem_e_sem_repetir(self):
        r = self.c.post("/api/catalogo", data={"id": [PSICOLOGIA_USP, MEDICINA_BAURU, PSICOLOGIA_USP, "x" * 16]})
        self.assertEqual([o["id"] for o in r.json["itens"]], [PSICOLOGIA_USP, MEDICINA_BAURU])
        for o in r.json["itens"]:
            self.assertEqual(self.c.get(o["url"]).status_code, 200)

    def test_pedidos_estranhos_sao_recusados(self):
        self.assertEqual(self.c.post("/api/catalogo", data={"id": list(catalogo())[:25]}).status_code, 400)
        self.assertEqual(self.c.post("/api/catalogo", data={"q": "A" * 5000}).status_code, 413)
        self.assertEqual(self.c.post("/api/catalogo", json={"q": "teste"}).status_code, 415)


class PaginaDoCursoTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_mostra_procura_vagas_e_quem_foi_chamado(self):
        curso = disputa.cursos()[PSICOLOGIA_USP]
        html = self.c.get(f"/ofertas/2026/{PSICOLOGIA_USP}").text
        self.assertRegex(html, r"<h1[^>]*>Psicologia</h1>")
        self.assertIn("810", html)
        self.assertIn(f"{curso['primeira']:,}".replace(",", "."), html)
        self.assertIn("22 acertos", html)
        self.assertIn(f"{curso['chamados']['total']} convocações", html)
        # O dado de um ano não vira promessa para o outro.
        self.assertNotRegex(html.casefold(), r"nota de corte é|você passa|chance de \d")

    def test_vagas_e_chamados_por_grupo_fecham_com_o_total(self):
        for o in disputa.cursos().values():
            grupos = disputa.chamados_por_grupo(o)
            if not grupos:
                continue
            soma = sum(grupos["total"].values())
            if grupos["parcial"]:
                # Só a USP tem listas sem grupo, publicadas pela Fuvest.
                self.assertEqual(o["escola"], "USP")
                self.assertLess(soma, o["chamados"]["total"])
            else:
                self.assertEqual(soma, o["chamados"]["total"], o["id"])
        html = self.c.get(f"/ofertas/2026/{PSICOLOGIA_USP}").text
        self.assertIn('id="meu-grupo"', html)
        self.assertIn("Vagas por escola", html)
        self.assertIn("de todos os cursos juntos", html)

    def test_estimativa_de_inscritos_por_grupo(self):
        self.assertEqual(disputa.parte_por_grupo(), {"A": 88, "C": 10, "B": 2})
        html = self.c.get(f"/ofertas/2026/{PSICOLOGIA_USP}").text
        dentro = html[html.index('id="mais-numeros"'):html.index('id="notas"')]
        self.assertIn("cerca de 88%", dentro)
        self.assertIn("estimativa para o estado todo", dentro)
        for numero, n in enumerate(disputa.cursos()[PSICOLOGIA_USP]["opcoes"], 1):
            self.assertIn(f"<b>{n:,}</b><span>{numero}ª opção</span>".replace(",", "."), dentro)

    def test_todas_as_paginas_abrem_inclusive_as_de_nome_longo_e_sem_fila(self):
        for codigo in (SEM_FILA, "5879ad5258ee95cf", *list(disputa.cursos())[::25]):
            with self.subTest(codigo=codigo):
                self.assertEqual(self.c.get(f"/ofertas/2026/{codigo}").status_code, 200)
                r = self.c.get(f"/ofertas/2026/{codigo}/vaga")
                self.assertEqual((r.status_code, r.headers["X-Robots-Tag"]), (200, "noindex"))
                self.assertIn(f'id="vaga-{codigo}"', r.text)

    def test_quadro_da_vaga_e_leve_e_guardado_no_navegador(self):
        r = self.c.get(f"/ofertas/2026/{PSICOLOGIA_USP}/vaga")
        self.assertNotIn("<html", r.text)
        self.assertIn("max-age=3600", r.headers["Cache-Control"])
        self.assertEqual(self.c.get(f"/ofertas/2026/{PSICOLOGIA_USP}/vaga", headers={"If-None-Match": r.headers["ETag"]}).status_code, 304)


class ListasDe2026Test(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_total_da_pagina_e_o_das_listas_publicadas(self):
        semestres = panorama_das_listas()["semestres"]
        do_csv = Counter()
        for r in chamadas():
            do_csv[r["semestre"]] += int(r["convocacoes"])
        self.assertEqual(semestres["2"][-1]["total"], do_csv["2"])
        # A Fuvest publicou outras listas da USP no primeiro semestre, fora do arquivo da Vunesp.
        fuvest = sum(sum(l["por_codigo"].values()) for l in ler("chamadas_fuvest.json")["chamadas"])
        self.assertEqual(semestres["1"][-1]["total"], do_csv["1"] + fuvest)

    def test_curso_ligado_mostra_a_lista_e_volta_para_a_pagina_dele(self):
        chamados = disputa.cursos()[MEDICINA_BAURU]["chamados"]
        r = self.c.get("/cursos-e-vagas", query_string=dict(aba="chamadas", codigo=chamados["codigo"], instituicao="USP", semestre="1"))
        self.assertEqual(r.headers["X-Robots-Tag"], "noindex")
        self.assertIn(f'href="/ofertas/2026/{MEDICINA_BAURU}"', r.text)
        # O mesmo código em outra universidade não empresta o curso.
        outra = self.c.get("/cursos-e-vagas", query_string=dict(aba="chamadas", codigo=chamados["codigo"], instituicao="UNESP", semestre="1"))
        self.assertNotIn(f'href="/ofertas/2026/{MEDICINA_BAURU}"', outra.text)

    def test_endereco_antigo_conserva_a_busca(self):
        r = self.c.get("/chamadas-anteriores?oferta=USP+55071%2F4&semestre=1")
        self.assertEqual(r.status_code, 301)
        self.assertEqual(self.c.get(r.location).status_code, 200)
        self.assertIn("aba=chamadas", r.location)
        self.assertIn("USP+55071/4", r.location.replace("%2F", "/"))
        vazia = self.c.get("/cursos-e-vagas?aba=chamadas&oferta=SEMRESULTADO")
        self.assertEqual(vazia.status_code, 200)


if __name__ == "__main__":
    unittest.main()
