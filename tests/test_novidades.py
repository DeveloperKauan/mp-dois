"""Novidades: o que entra, quando aparece, quando some e o que a conferência barra."""
from contextlib import contextmanager
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest.mock import patch

from app import app
import novidades
from tempo import BRASILIA

RAIZ = Path(__file__).resolve().parents[1]
MODELO = {"id": "teste", "data": "2026-12-20", "sobre": "usp", "titulo": "Notícia de teste",
          "resumo": "Texto de teste.", "fonte": "Fuvest", "link": "https://www.fuvest.br/"}


def em(ano, mes, dia, hora=12, minuto=0):
    return datetime(ano, mes, dia, hora, minuto, tzinfo=BRASILIA)


@contextmanager
def no_ar(agora, *itens):
    certas, problemas = novidades.conferir([{**MODELO, **i} for i in itens])
    assert not problemas, problemas
    with patch("novidades.todas", return_value=certas), patch("edicao.relogio_brasilia", return_value=agora), \
            patch("app.relogio_brasilia", return_value=agora):
        yield


class ArquivoTest(unittest.TestCase):
    def test_arquivo_publicado_esta_certo(self):
        itens = json.loads((RAIZ / "conteudo/novidades.json").read_text(encoding="utf-8"))
        certas, problemas = novidades.conferir(itens)
        self.assertEqual(problemas, [])
        self.assertEqual(len(certas), len(itens))
        with app.app_context():
            for n in certas:
                if n.site_link:
                    self.assertEqual(app.test_client().get(n.site_link, follow_redirects=True).status_code, 200, n.id)

    def test_exemplo_do_guia_passa_na_conferencia(self):
        guia = (RAIZ / "conteudo/LEIA-ME.md").read_text(encoding="utf-8")
        exemplo = json.loads(re.search(r"```json\n(.*?)```", guia, re.S).group(1))
        self.assertEqual(novidades.conferir([exemplo])[1], [])
        campos = set(re.findall(r"^\| `(\w+)` \|", guia, re.M))
        self.assertEqual(campos, novidades.OBRIGATORIOS | novidades.OPCIONAIS)

    def test_conferir_pela_linha_de_comando(self):
        r = subprocess.run([sys.executable, "novidades.py"], cwd=RAIZ, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("notícias certas", r.stdout)


class ConferenciaTest(unittest.TestCase):
    def test_explica_o_erro_em_portugues(self):
        for troca, aviso in (
            ({"titulo": "a" * 81}, "titulo tem 81 letras"), ({"titulo": "Termina com ponto."}, "ponto final"),
            ({"resumo": "Com travessão — no meio."}, "use só frases"), ({"resumo": "Veja https://exemplo.com"}, "use só frases"),
            ({"link": "https://twitter.com/x"}, "site oficial"), ({"link": "http://www.fuvest.br/"}, "site oficial"),
            ({"link": "https://fuvest.br.exemplo.com/"}, "site oficial"), ({"sobre": "puc"}, "sobre precisa ser"),
            ({"data": "20/12/2026"}, "fora do formato"), ({"data": "2026-02-30"}, "não existe no calendário"), ({"id": "Com Espaço"}, "id só pode ter"),
            ({"prazo": {"ate": "2026-12-01", "para": "x"}}, "prazo termina antes"), ({"foto": "x.jpg"}, "campo que não existe: foto"),
            ({"no_site": {"texto": "Ver", "link": "//exemplo.com"}}, "começando com /"),
        ):
            with self.subTest(aviso=aviso):
                certas, problemas = novidades.conferir([{**MODELO, **troca}])
                self.assertEqual(certas, ())
                self.assertIn(aviso, problemas[0])

    def test_uma_noticia_errada_nao_derruba_as_outras(self):
        certas, problemas = novidades.conferir([MODELO, {**MODELO, "titulo": ""}, {**MODELO, "id": "outra"}, MODELO, "texto"])
        self.assertEqual([n.id for n in certas], ["teste", "outra"])
        self.assertEqual(len(problemas), 3)


class NoAr(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_agendada_espera_o_dia_e_a_que_sai_some(self):
        item = {"data": "2026-12-20", "sai_em": "2026-12-22"}
        for agora, aparece in ((em(2026, 12, 19, 23, 59), False), (em(2026, 12, 20, 0), True),
                               (em(2026, 12, 21, 23, 59), True), (em(2026, 12, 22, 0), False)):
            with self.subTest(agora=agora), no_ar(agora, item):
                self.assertEqual("Notícia de teste" in self.c.get("/novidades").text, aparece)

    def test_prazo_com_hora_fecha_no_minuto(self):
        item = {"prazo": {"ate": "2027-01-08 12:00", "para": "se inscrever no ENEM-USP"}}
        for agora, aberta in ((em(2027, 1, 8, 11, 59), True), (em(2027, 1, 8, 12), False)):
            with no_ar(agora, item):
                self.assertEqual(bool(novidades.abertas(agora)), aberta)
                self.assertEqual("Ainda dá tempo" in self.c.get("/novidades").text, aberta)
        # Sem hora, vale o dia inteiro.
        with no_ar(em(2027, 1, 8, 23, 59), {"prazo": {"ate": "2027-01-08", "para": "x"}}):
            self.assertTrue(novidades.abertas(em(2027, 1, 8, 23, 59)))
            self.assertFalse(novidades.abertas(em(2027, 1, 9, 0)))

    def test_capa_mostra_as_principais_e_some_sem_noticia(self):
        with no_ar(em(2026, 12, 21), {}, {"id": "do-provao", "sobre": "provao", "titulo": "Notícia do Provão", "data": "2026-12-15"}):
            capa, inicio = self.c.get("/").text, self.c.get("/inicio").text
        # A capa dá só a principal, que é a do Provão. "Meu curso" mostra as próximas também.
        cartao = re.search(r'<a [^>]*id="avisos" href="/novidades">.*?</a>', capa, re.S).group(0)
        self.assertIn("Notícia do Provão", cartao)
        self.assertNotIn("Notícia de teste", capa)
        self.assertLess(inicio.index("Notícia do Provão"), inicio.index("Notícia de teste"))
        with patch("novidades.todas", return_value=()):
            self.assertNotIn('id="avisos"', self.c.get("/").text)

    def test_filtro_por_vestibular(self):
        with no_ar(em(2026, 12, 21), {}, {"id": "da-unesp", "sobre": "unesp", "titulo": "Notícia da Unesp"}):
            r = self.c.get("/novidades?vestibular=unesp")
            lista = r.text.split('id="noticias"', 1)[1].split("</section>", 1)[0]
            self.assertIn("Notícia da Unesp", lista)
            self.assertEqual(r.headers["X-Robots-Tag"], "noindex")
            self.assertEqual(self.c.get("/novidades?vestibular=inventado").status_code, 200)

    def test_toda_noticia_leva_a_fonte_oficial(self):
        with app.test_request_context():
            agora = em(2026, 12, 25)
            with patch("edicao.relogio_brasilia", return_value=agora):
                html = self.c.get("/novidades").text
                for n in novidades.visiveis(agora):
                    self.assertIn(f'id="{n.id}"', html)
                    self.assertIn(n.link.replace("&", "&amp;"), html)

    def test_nada_no_arquivo_nao_quebra_o_site(self):
        with patch("novidades.todas", return_value=()):
            for rota in ("/", "/novidades", "/inicio", "/agenda"):
                self.assertEqual(self.c.get(rota).status_code, 200, rota)


if __name__ == "__main__":
    unittest.main()
