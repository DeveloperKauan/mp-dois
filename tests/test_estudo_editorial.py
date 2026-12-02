"""Estante B14: seleção pública sem extrapolar o período de um recurso."""
import unittest
from urllib.parse import parse_qs, urlsplit
from html.parser import HTMLParser

from app import app
from estudo_editorial import EXEMPLOS, estante
from recursos_editoriais import listar_recursos


class Links(HTMLParser):
    def __init__(self, texto):
        super().__init__()
        self.enderecos = []
        self.feed(texto)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.enderecos.append(dict(attrs).get("href", ""))


class EstudoEditorialTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_exemplos_batem_com_as_edicoes_catalogadas(self):
        for r in listar_recursos("temas"):
            cobertura = {(s, a) for s, anos in r.edicoes_por_serie for a in anos}
            amostras = {(s, a) for s, anos in EXEMPLOS[r.disciplina].items() for a in anos}
            self.assertEqual(cobertura, amostras, r.id)
            for s, a in cobertura:
                consulta = estante(dict(disciplina=r.disciplina, serie=str(s), edicao=str(a)))
                self.assertEqual(consulta["exemplo"][:2], (s, a))
                self.assertEqual(consulta["tema"], r)

    def test_roteiros_nao_sao_tematicos_nem_um_cronograma_atual(self):
        resp = self.c.get("/estudar?disciplina=matematica&serie=3&edicao=2025&mes=2026-03")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("área de figuras planas", resp.text)
        self.assertIn("Lorranny Cristiny", resp.text)
        self.assertIn("Abrir checklist de março no Google Docs", resp.text)
        links = [x for x in Links(resp.text).enderecos if urlsplit(x).hostname == "docs.google.com"]
        self.assertEqual(len(links), 2)
        self.assertEqual(set(links), {listar_recursos("temas", disciplina="matematica")[0].destino_publico,
                                     listar_recursos("checklist")[0].destino_publico})

    def test_recorte_ausente_e_parametros_invalidos_nao_alargam_busca(self):
        for d in [
            dict(disciplina="filosofia",serie="2",edicao="2025"), dict(disciplina="sociologia",serie="1",edicao="2024"),
            dict(disciplina="matematica",edicao="2026"), dict(disciplina="quimica",serie="3"),
            dict(disciplina="matematica",edicao="2099"), dict(disciplina="matematica",serie="9"),
            dict(disciplina="inexistente"), dict(serie="2",edicao="2024"),
        ]:
            with self.subTest(d):
                resp = self.c.get("/estudar", query_string=d)
                self.assertEqual(resp.status_code, 200)
                self.assertNotIn("Abrir temas de ", resp.text)
                urls = Links(resp.text).enderecos
                rota = next(u for u in urls if urlsplit(u).path == "/estudar/provas" and "de=revisao" in u)
                volta = next(u for u in Links(self.c.get(rota).text).enderecos if urlsplit(u).fragment == "resultado-temas")
                self.assertEqual(urlsplit(volta).path, "/estudar")
                self.assertTrue(set(parse_qs(urlsplit(volta).query)) <= {"disciplina","serie","edicao","mes"})
        self.assertIn("Não há checklist publicado", self.c.get("/estudar?mes=2099-99").text)

    def test_origem_do_filtro_so_le_parametros_publicos(self):
        url = "/estudar/provas?de=revisao&serie=2&r_disciplina=filosofia&r_serie=2&r_edicao=2025&r_nota=111&r_texto=exemplo-nao-enviar"
        r = self.c.post(url, data=dict(serie="EM-2ª série",dia1="30",dia2="31"))
        self.assertNotIn("exemplo-nao-enviar",r.text)
        self.assertEqual(r.headers["Cache-Control"],"private, no-store")
        volta = next(u for u in Links(r.text).enderecos if urlsplit(u).fragment == "resultado-temas")
        self.assertEqual(parse_qs(urlsplit(volta).query),{"disciplina":["filosofia"],"serie":["2"],"edicao":["2025"]})
