import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from app import app
from avisos_home import avisos_ativos


def em(utc):
    return datetime.fromisoformat(utc).replace(tzinfo=timezone.utc)


class AvisosHomeTest(unittest.TestCase):
    def home_em(self, utc):
        with patch("guia.avisos_ativos", return_value=avisos_ativos(em(utc))):
            resposta = app.test_client().get("/agenda")
        self.assertEqual(resposta.status_code, 200)
        return resposta.text

    def test_lp_exibe_avisos_ativos_depois_das_ferramentas(self):
        with patch("app.avisos_ativos", return_value=avisos_ativos(em("2026-12-14T12:00"))):
            html = app.test_client().get("/").text
        trecho = html.split('id="avisos"', 1)[1].split("</section>", 1)[0]
        self.assertLess(html.index('href="/simular"'), html.index('id="avisos"'))
        self.assertIn("Curso gratuito de programação · USP", trecho)
        self.assertIn("Unesp-Enem 2027", trecho)
        self.assertIn("Gabaritos da 3ª série · 2026", trecho)
        self.assertNotIn("Conferir aplicação extra", trecho)
        self.assertNotIn("Pediu isenção ou desconto", trecho)
        with patch("app.avisos_ativos", return_value=avisos_ativos(em("2027-01-15T03:00"))):
            self.assertNotIn('id="avisos"', app.test_client().get("/").text)

    def test_avisos_2026_separam_series_e_nao_anunciam_gabarito_definitivo(self):
        novo = "Provas e gabaritos da 1ª e 2ª séries · 2026"
        for instante, visivel in (("2026-12-14T19:29", False),
                                  ("2026-12-14T19:30", True),
                                  ("2027-01-07T03:00", False)):
            with self.subTest(instante=instante):
                with patch("app.avisos_ativos", return_value=avisos_ativos(em(instante))):
                    html = app.test_client().get("/").text
                self.assertEqual(novo in html, visivel)
                if visivel:
                    aviso = html.split(novo, 1)[1].split("</li>", 1)[0]
                    self.assertIn("provas principal e extra", aviso)
                    self.assertIn("código e a versão", aviso)
                    self.assertIn("Gabaritos da 3ª série · 2026", html)
                    self.assertIn('href="https://provaopaulistaseriado.vunesp.com.br/"', aviso)
                    self.assertIn("Ver provas e gabaritos na Vunesp", aviso)
                    self.assertNotIn("definitivo", aviso)

    def test_primeira_dobra_e_links_sem_js(self):
        html = self.home_em("2026-12-08T20:00")
        self.assertLess(html.index("Simulador"), html.index('Adicionar à agenda'))
        self.assertLess(html.index('Adicionar à agenda'), html.index('id="avisos"'))
        for url in ("https://provaopaulistaseriado.vunesp.com.br/",
                    "https://www.fuvest.br/enem-usp/",
                    "https://www.vunesp.com.br/VNSP2604"):
            self.assertIn(f'href="{url}"', html.split('id="avisos"', 1)[1].split("</section>", 1)[0])
        self.assertIn("extra de novembro", html)
        self.assertIn("separadas do Provão Paulista", html)
        self.assertIn("18 de janeiro", html)

    def test_usp_prazos_e_excecoes_no_proprio_cartao(self):
        html = self.home_em("2026-12-12T15:00")
        self.assertEqual(html.count("ENEM-USP 2027"), 1)
        cartao = html.split("ENEM-USP 2027", 1)[1].split("</article>", 1)[0]
        self.assertIn("Enem 2026. Inscreva-se até 8 de janeiro, ao meio-dia", cartao)
        self.assertIn("Sem isenção, pague R$ 50 até 11 de janeiro", cartao)
        self.assertIn("vestibular Fuvest 2027? Mantenha os mesmos cursos e a ordem", cartao)
        self.assertIn("exceto se a Fuvest não chamou você para a 2ª fase", cartao)
        self.assertIn("ou se esses cursos não têm vagas no ENEM-USP", cartao)
        self.assertIn('href="https://www.fuvest.br/enem-usp/"', cartao)
        self.assertIn("Ver inscrição na Fuvest", cartao)
        self.assertNotIn("Provão Paulista", cartao)

    def test_usp_publicacao_e_expiracao_no_fuso_correto(self):
        self.assertNotIn("ENEM-USP 2027", self.home_em("2026-12-08T14:59"))
        self.assertIn("ENEM-USP 2027", self.home_em("2026-12-08T15:00"))
        self.assertIn("ENEM-USP 2027", self.home_em("2027-01-08T14:59"))
        html = self.home_em("2027-01-08T15:00")
        self.assertNotIn("ENEM-USP 2027", html)
        self.assertNotIn("vestibular Fuvest 2027?", html)
        self.assertNotIn("Ver inscrição na Fuvest", html)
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
        self.assertLess(html.index("Simulador"), html.index(titulo))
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

    def test_unesp_recurso_so_na_janela_e_sem_duplicar_cartao(self):
        linha = "Se o pedido foi negado, use Recursos em 11 ou 12 de dezembro."
        self.assertNotIn(linha, self.home_em("2026-12-11T12:59"))
        for instante in ("2026-12-11T13:00", "2026-12-13T02:59"):
            with self.subTest(instante=instante):
                html = self.home_em(instante)
                self.assertLess(html.index("Simulador"), html.index('id="avisos"'))
                self.assertEqual(html.count("Unesp-Enem 2027"), 1)
                self.assertIn("Pediu isenção ou desconto em novembro?", html)
                self.assertIn(linha, html)
                self.assertIn("Confira o horário na Vunesp", html)
                self.assertIn('href="https://www.vunesp.com.br/VNSP2604"', html)
        html = self.home_em("2026-12-13T03:00")
        self.assertNotIn(linha, html)
        self.assertIn("Ver inscrição da Unesp", html)
        self.assertIn("Enem 2025 ou 2026. Inscreva-se até 14 de janeiro.", html)

    def test_sem_painel_vazio_antes_ou_depois(self):
        self.assertNotIn('id="avisos"', self.home_em("2026-12-07T23:14"))
        self.assertNotIn('id="avisos"', self.home_em("2027-01-15T03:00"))
