import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from app import app
from avisos_home import avisos_ativos


def em(utc):
    return datetime.fromisoformat(utc).replace(tzinfo=timezone.utc)


class AvisosHomeTest(unittest.TestCase):
    def home_em(self, utc):
        with patch("app.avisos_ativos", return_value=avisos_ativos(em(utc))):
            resposta = app.test_client().get("/")
        self.assertEqual(resposta.status_code, 200)
        return resposta.text

    def test_primeira_dobra_e_links_sem_js(self):
        html = self.home_em("2026-12-08T20:00")
        self.assertLess(html.index("Abrir calculadora"), html.index('id="avisos"'))
        for url in ("https://provaopaulistaseriado.vunesp.com.br/",
                    "https://www.fuvest.br/enem-usp/",
                    "https://www.vunesp.com.br/VNSP2604"):
            self.assertIn(f'href="{url}"', html.split('id="avisos"', 1)[1].split("</section>", 1)[0])
        self.assertIn("extra de novembro", html)
        self.assertIn("separadas do Provão Paulista", html)
        self.assertIn("18 de janeiro", html)

    def test_usp_publicacao_e_expiracao_no_fuso_correto(self):
        self.assertNotIn("ENEM-USP 2027", self.home_em("2026-12-08T14:59"))
        self.assertIn("ENEM-USP 2027", self.home_em("2026-12-08T15:00"))
        self.assertIn("ENEM-USP 2027", self.home_em("2027-01-08T14:59"))
        html = self.home_em("2027-01-08T15:00")
        self.assertNotIn("ENEM-USP 2027", html)
        self.assertIn("Unesp-Enem 2027", html)

    def test_extra_so_para_convocados_e_some_no_ultimo_fechamento(self):
        antes = self.home_em("2026-12-10T10:44").split('id="avisos"', 1)[1].split("</section>", 1)[0]
        self.assertIn('href="/provao-2026#aplicacao-extra"', antes)
        self.assertIn("Só para convocados", antes)
        self.assertIn("7h45", antes)
        self.assertNotIn("Conferir aplicação extra", self.home_em("2026-12-10T10:45"))
        calendario = app.test_client().get("/provao-2026").text
        self.assertIn('id="aplicacao-extra"', calendario)

    def test_curso_usp_sem_sobrepor_aviso_extra_e_expira_no_fuso(self):
        titulo = "Curso gratuito de programação · USP"
        self.assertNotIn(titulo, self.home_em("2026-12-10T10:44"))
        html = self.home_em("2026-12-10T10:45")
        self.assertLess(html.index("Abrir calculadora"), html.index(titulo))
        self.assertNotIn("Conferir aplicação extra", html)
        self.assertIn("Inscrever-se no Apolo", html)
        self.assertIn("até 18 de dezembro, às 23h59", html)
        self.assertIn(
            'href="https://portalservicos.usp.br/apolo/inscricaoPublicaFormTurmaListar'
            '?codcurceu=550400627&amp;codedicurceu=26001&amp;codund=55&amp;numseqofeedi=1&amp;oriins=W"',
            html,
        )
        self.assertIn(titulo, self.home_em("2026-12-19T02:59"))
        self.assertNotIn(titulo, self.home_em("2026-12-19T03:00"))

    def test_sem_painel_vazio_antes_ou_depois(self):
        self.assertNotIn('id="avisos"', self.home_em("2026-12-07T23:14"))
        self.assertNotIn('id="avisos"', self.home_em("2027-01-15T03:00"))
