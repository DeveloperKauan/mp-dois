"""B10, identificação por oferta e duas escalas de ingresso. Apenas insumos públicos ou fictícios."""
from html import unescape
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from app import app
from test_lote_atomico import BASE, escrever


BAURU = "6a1ee0bdb1bc744f"
RIBEIRAO = "b5f089b5f840a5e8"
FISICA_MEDICA = "f145917b66498242"
BOTUCATU = "c74ea7fefe2a31a2"
AMERICANA = "c4eb0d6fad3253cb"
PAGINA = "/ofertas/2026/" + BAURU


def bloco(html, marcador, fim):
    return html.split(marcador, 1)[1].split(fim, 1)[0]


def texto(html):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def pares(html):
    tabela = bloco(html, '<table class="b10-espelho"', "</table>")
    return [[texto(c) for c in re.findall(r"<td>(.*?)</td>", linha, re.S)]
            for linha in re.findall(r"<tr role=\"row\">(.*?)</tr>", tabela, re.S) if "<td>" in linha]


class FichaComparar(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_grupo_no_topo_zero_nao_e_nulo_nem_numerador_geral(self):
        for id_, grupo, reserva, ns in [(BAURU, "B", "", ["1","1"]), (BOTUCATU, "B", "EP", ["0"]),
                                       (FISICA_MEDICA, "B", "EP", ["0"]), (AMERICANA, "B", "PPI", ["2"])]:
            with self.subTest(oferta=id_):
                h = self.c.get("/ofertas/2026/"+id_, query_string={"grupo_vagas": grupo, "reserva_vagas": reserva}).text
                vagas = bloco(h, 'id="meu-grupo"', '<details class="b10-seletor"')
                self.assertEqual(re.findall(r"<dd>([0-9]+) ", vagas), ns)
                self.assertNotIn("opções por vaga", vagas)
                if id_ in (FISICA_MEDICA, BOTUCATU):
                    self.assertIn("remanejamento", vagas)
                elif id_ == AMERICANA:
                    self.assertIn("Sem reserva PPI separada", vagas)
                    self.assertNotIn("<dt>PPI", vagas)
        for grupo in ("A", "C"):
            fisica = self.c.get("/ofertas/2026/" + FISICA_MEDICA, query_string={"grupo_vagas": grupo}).text
            vagas_fisica = bloco(fisica, 'id="meu-grupo"', '<details class="b10-seletor"')
            self.assertEqual(re.findall(r"<dd>([0-9]+) ", vagas_fisica), ["1", "1"])
            self.assertIn("49 primeiras opções / 4 vagas totais", texto(fisica))
            self.assertIn("213 escolhas / 4 vagas totais", texto(fisica))
        h = self.c.get(PAGINA + "?grupo_vagas=A").text
        self.assertLess(h.index('id="meu-grupo"'), h.index('id="referencia-oferta"'))
        self.assertLess(h.index('id="referencia-oferta"'), h.index('id="procura"'))
        self.assertIn("28/11/2026 às 14h40", texto(h))
        self.assertIn("702 primeiras opções / 9 vagas totais", texto(h))
        self.assertIn("2.586 escolhas / 9 vagas totais", texto(h))
        hist = bloco(h, '<ol class="ficha-barras"', '</ol>')
        self.assertEqual(re.findall(r"<b>(\d+)</b>", hist), ["9","1","0","1","0","0"])

    def test_publicacoes_de_uma_oferta_nao_migram_a_outra(self):
        itens = [dict(BASE, oferta_id=RIBEIRAO, referencia_id="sintetico-ribeirao", grupo="B",
                      menor_nota="73.001"),
                 dict(BASE, oferta_id=BAURU, referencia_id="sintetico-bauru", grupo="C", n_publicavel=12,
                      tipo="faixa", menor_nota=None, faixa={"de":"71.01","ate":"81.03"},
                      autorizacao_individual=False, estabilidade_validada=True, protecao_validada=True)]
        with tempfile.TemporaryDirectory() as tmp:
            escrever(Path(tmp), "sintetico-b10", itens)
            with patch.dict(app.config, PROVAO_LOTE_PUBLICO=tmp):
                dados = {"grupo_vagas":"B", "reserva_vagas":"EP", "grupo_filtro":"C", "reserva_filtro":"exemplo",
                         "acao_comparacao":"aplicar", "comparar_id":RIBEIRAO, "comparar_grupo":"A",
                         "comparar_reserva":"PPI", "comparar_grupo_hist":"B"}
                r=self.c.post(PAGINA,data=dados)
                vagas, notas, primeiras, todas, listas = pares(r.text)
                self.assertEqual(vagas,["Grupo B EP: 1","Grupo A PPI: 5"])
                self.assertIn("71,01 a 81,03", notas[0])
                self.assertNotIn("73,001", notas[0])
                self.assertIn("73,001", notas[1])
                self.assertIn("1 nota relatada", notas[1])
                self.assertNotIn("71,01", notas[1])
                self.assertIn("702 primeiras opções / 9 vagas", primeiras[0])
                self.assertIn("828 primeiras opções / 14 vagas", primeiras[1])
                self.assertNotEqual(todas[0], todas[1])
                self.assertIn("4ª lista", listas[0])
                self.assertIn("Sem histórico confirmado", listas[1])
                dados.update(ingresso_filtro="2027")
                notas=pares(self.c.post(PAGINA,data=dados).text)[1]
                self.assertTrue(all("Sem referência" in celula for celula in notas))

    def test_comparar_trocar_remover_erro_e_mudar_busca_preservam_a_primeira(self):
        for tentativa in (BAURU,"id-sem-oferta",""):
            r=self.c.post(PAGINA,data={"acao_comparacao":"aplicar","comparar_id":tentativa,"segunda":RIBEIRAO})
            self.assertIn("Escolha outra oferta",r.text)
            self.assertIn("USP Ribeirão Preto",texto(bloco(r.text,'class="b10-espelho"','</table>')))
        r=self.c.post(PAGINA,data={"acao_comparacao":"buscar","segunda":RIBEIRAO,"comparar_busca":"zzzz-sem-oferta"})
        self.assertIn("Não encontramos outra oferta com esse nome",r.text)
        self.assertIn('class="b10-espelho"',r.text)
        r=self.c.post(PAGINA,data={"acao_comparacao":"remover","segunda":RIBEIRAO})
        self.assertNotIn('class="b10-espelho"',r.text)
        self.assertIn('<h1 id="titulo-curso">Medicina',r.text)

    def test_retorno_parcial_nao_aplica_piso_de_2026_a_coorte_futura_ou_manual(self):
        for coorte in ("regular_2027", "regular_2028", "manual"):
            with self.subTest(coorte=coorte):
                r = self.c.post(PAGINA, data={"coorte": coorte, "tipo_resultado": "acertos", "valor_resultado": "55"},
                                headers={"X-Meu-Provao": "retorno"})
                self.assertEqual(r.status_code, 200)
                self.assertIn("não se aplica à edição do seu cenário", r.text)
                self.assertNotIn("mínimo de 22", r.text)
                self.assertNotIn('class="retorno-indicadores"', r.text)

    def test_recortes_publicos_e_bagagem_privada_na_rota_canonica(self):
        publicos={"q":"medicina","pagina":"2","grupo_vagas":"B","reserva_vagas":"PPI","item_lista":BAURU}
        pessoais={"coorte":"regular_2027","p1":"55","p2":"56","meta_pessoal_iii":"62"}
        r=self.c.post(PAGINA,query_string=publicos,data={**pessoais,"acao_comparacao":"aplicar","comparar_id":RIBEIRAO})
        self.assertEqual(r.headers["Cache-Control"],"private, no-store")
        self.assertEqual(r.headers["Referrer-Policy"],"no-referrer")
        urls=[unescape(u) for u in re.findall(r'(?:href|action)="([^"]+)"',r.text)]
        for u in urls:
            self.assertTrue({"p1","p2","red","meta_pessoal_iii","valor_resultado"}.isdisjoint(parse_qs(urlsplit(u).query)),u)
        self.assertIn("https://mp-dois.onrender.com"+PAGINA,urls)
        self.assertIn('name="meta_pessoal_iii" value="62"',r.text)
        r=self.c.post("/planejar",data={**publicos,**pessoais,"oferta_preferida":BAURU})
        self.assertIn('name="pagina" value="2"',r.text)
        self.assertIn('name="grupo_vagas" value="B"',r.text)
        self.assertIn('name="item_lista" value="'+BAURU+'"',r.text)
