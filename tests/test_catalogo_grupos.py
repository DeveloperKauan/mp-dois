"""Recortes públicos. Números em fixtures locais, nunca boletins de estudantes."""
import re
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from analises import GRUPOS_VAGAS, recorte_vagas, volta_catalogo_url
from app import app
from dados_planejamento import pacote_p2
from ofertas import buscar_ofertas, identificador


BAURU = "6a1ee0bdb1bc744f"
ENFERMAGEM = "c74ea7fefe2a31a2"
AMERICANA = "c4eb0d6fad3253cb"
FISICA_MEDICA = "f145917b66498242"


def exemplo(codigo, instituicao, ep, ppi):
    return dict(oferta_id=codigo, instituicao_id=instituicao, edicao_prova=2026, ano_ingresso=2027, semestre=1,
                por_reserva={"EP": dict(zip(GRUPOS_VAGAS, ep)), "PPI": dict(zip(GRUPOS_VAGAS, ppi))})


def linha(html, codigo):
    return html.split(f'id="oferta-{codigo}"', 1)[1].split("</li>", 1)[0]


class CatalogoGruposTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()
        self.pacote = pacote_p2()
        self.amostra = [exemplo(BAURU, "USP", (3, 1, 1), (2, 1, 1)),
                        exemplo(ENFERMAGEM, "UNESP", (1, 0, 1), (1, 0, 0)),
                        exemplo(AMERICANA, "FATEC", (10, 2, 3), (0, 0, 0)),
                        exemplo(FISICA_MEDICA, "USP", (1, 0, 1), (1, 0, 1))]
        docs = dict(self.pacote)
        docs["catalogo.json"] = dict(self.pacote["catalogo.json"], vagas_por_grupo_verificadas=self.amostra)
        mocked = patch("dados_planejamento.pacote_p2", return_value=docs)
        mocked.start()
        self.addCleanup(mocked.stop)

    def test_sem_inventar_para_celula_ou_periodo_ausentes(self):
        boa = self.amostra[0]
        self.assertIsNone(recorte_vagas(boa, "", "PPI"))
        for ruim in [None, dict(boa, semestre=2), dict(boa, ano_ingresso=2026), dict(boa, edicao_prova=2025),
                     dict(boa, por_reserva={"EP": {"B": None}}),
                     dict(boa, por_reserva={"EP": {"B": False}})]:
            self.assertEqual(recorte_vagas(ruim, "B", "EP"), {"conhecido": False})

    def test_duas_reservas_e_zero_do_edital(self):
        for q, codigo, valores, termos in [
            ("medicina bauru", BAURU, ["1", "1"], ["EP", "PPI"]),
            ("enfermagem botucatu", ENFERMAGEM, ["0", "0"], ["EP", "PPI"]),
            ("fisica medica sao paulo", FISICA_MEDICA, ["0", "0"], ["EP", "PPI"]),
        ]:
            with self.subTest(codigo=codigo):
                r = self.c.get("/cursos-e-vagas", query_string={"q": q, "grupo_vagas":"B"})
                self.assertEqual(r.status_code, 200)
                card = linha(r.text, codigo)
                self.assertEqual(re.findall(r"<dd>([0-9]+) ", card), valores)
                for termo in termos:
                    self.assertIn(termo, card)
                for termo in ("chamada", "por vaga", "candidatos", "chance", "opções/vaga"):
                    self.assertNotIn(termo, card)

    def test_escolher_ppi_nao_exclui_fatec_ou_atribui_sua_celula_a_outra_reserva(self):
        r = self.c.get("/cursos-e-vagas?q=analise+americana+manha&grupo_vagas=B&reserva_vagas=PPI")
        card = linha(r.text, AMERICANA)
        self.assertIn("<dt>EP</dt><dd>2 ", card)
        self.assertIn("Sem reserva PPI separada na Fatec", card)
        self.assertNotIn("<dt>PPI</dt>", card)
        r = self.c.get("/cursos-e-vagas?q=medicina+bauru&grupo_vagas=A&reserva_vagas=PPI")
        card = linha(r.text, BAURU)
        self.assertIn("<dt>PPI</dt><dd>2 ", card)
        self.assertNotIn("<dt>EP</dt>", card)

    def test_sem_grupo_nao_confunde_vagas_gerais_historico_ou_ref_da_oferta(self):
        r = self.c.get("/analises?aba=ofertas&q=medicina+bauru&grupo_filtro=B&reserva_vagas=PPI")
        self.assertIn("Escolha o grupo", r.text)
        self.assertNotIn("<dd>", linha(r.text, BAURU))
        self.assertIn("grupo_filtro=B", linha(r.text, BAURU))
        self.assertNotIn("grupo_vagas=B", linha(r.text, BAURU))
        for campo in ("grupo_vagas=B","reserva_vagas=EP"):
            self.assertEqual(self.c.get("/cursos-e-vagas?" + campo).headers.get("X-Robots-Tag"), "noindex")

    def test_alfa_desempata_identidade_paginacao_busca_e_orcamento(self):
        ofertas = buscar_ofertas("", "curso")
        self.assertEqual(len(ofertas), 925)
        r = self.c.get("/cursos-e-vagas")
        self.assertLessEqual(len(r.data), 35000)
        self.assertEqual(r.text.count('class="nome-oferta"'),10)
        self.assertEqual(r.text.count('name="valor_resultado"'),0)
        self.assertNotIn('id="bagagem-catalogo"',r.text)
        self.assertIn("Página 1 de 93",r.text)
        r2 = self.c.get("/cursos-e-vagas?pagina=2000")
        self.assertIn("Página 93 de 93",r2.text)
        self.assertEqual(r2.text.count('class="nome-oferta"'),5)
        self.assertIn("Página 1 de 93", self.c.get("/cursos-e-vagas?pagina=zero").text)
        self.assertFalse(set(re.findall(r'id="oferta-([0-9a-f]{16})"',r.text)) &
                         set(re.findall(r'id="oferta-([0-9a-f]{16})"',r2.text)))

    def test_inovasaude_encontra_so_a_unidade_certa_sem_trocar_ids(self):
        esperadas = {"9c22090c6a869f08", "6f311c6eef99593f"}
        for busca in ("InovaSaúde", "Inova Saúde", "Fatec InovaSaúde Barueri"):
            with self.subTest(busca=busca):
                self.assertEqual({identificador(o) for o in buscar_ofertas(busca)}, esperadas)
        self.assertGreater(len(buscar_ofertas("Fatec Barueri")), len(esperadas))
        r = self.c.get("/cursos-e-vagas", query_string={"q": "InovaSaúde", "grupo_vagas": "B"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(set(re.findall(r'id="oferta-([0-9a-f]{16})"', r.text)), esperadas)

    def test_destino_de_volta_existe_quando_o_filtro_muda(self):
        for busca, ancora in (("medicina bauru", "oferta-"+BAURU), ("outro-inexistente", "resultado-ofertas")):
            with app.test_request_context("/ofertas/2026/"+BAURU, query_string={"item_lista":BAURU,"q":busca,"grupo_vagas":"C"}):
                volta = urlsplit(volta_catalogo_url(BAURU))
            self.assertEqual(volta.fragment, ancora)
            self.assertIn("grupo_vagas=C", volta.query)
            self.assertNotIn("item_lista",volta.query)
            self.assertIn(f'id="{ancora}"',self.c.get(volta.path+"?"+volta.query).text)

    def test_cenario_no_post_uma_so_bagagem_e_destinos_sem_notas(self):
        r = self.c.post("/cursos-e-vagas",data={"coorte":"regular_2027","p1":"55","p2":"56","q":"medicina bauru","grupo_vagas":"B"})
        self.assertEqual(r.headers["Cache-Control"],"private, no-store")
        self.assertIn('id="bagagem-catalogo"',r.text)
        self.assertIn('name="p1" value="55"',r.text)
        self.assertRegex(linha(r.text,BAURU),r'form="bagagem-catalogo" formaction="/ofertas/2026/' + BAURU)
        for url in re.findall(r'(?:href|action)="([^"]+)"',r.text):
            self.assertNotRegex(url,r"[?&](?:p1|p2|red|meta|acertos|valor_resultado)=")
