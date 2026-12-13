"""B15: rótulo de cada ação acompanha o destino que realmente está disponível."""
import unittest
from unittest.mock import patch
from app import app
from canais_editoriais import canais_do_projeto
from recursos_editoriais import CADASTRO_EDITORIAL


class CanaisProjetoTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_distingue_fontes_finalidades_e_afirmacoes(self):
        texto = self.c.get("/").text
        self.assertIn('id="monitoria" tabindex="-1"',texto)
        self.assertIn('id="comunidade" tabindex="-1"',texto)
        self.assertIn('O formulário de dúvidas não está disponível sem login',texto)
        self.assertNotIn("forms.gle",texto)
        monitoria = texto.split('<section class="lp-monitoria"', 1)[1].split('</section>', 1)[0]
        self.assertIn("Em 2026, mais de 200 alunos que passaram pela nossa monitoria foram aprovados.", monitoria)
        self.assertIn("Segundo o balanço informado pelo Meu Provão.", monitoria)
        self.assertNotIn("plantão confirmado hoje",texto)
        self.assertIn(CADASTRO_EDITORIAL["whatsapp"].destino_publico,texto)
        self.assertIn(CADASTRO_EDITORIAL["discord"].destino_publico,texto)
        self.assertIn('Área do Estudante da Vunesp',texto)
        self.assertIn('/formulario',texto)

    def test_monitoria_na_capa_no_resultado_e_no_rodape(self):
        dados = dict(modo="regular", p1=50, p2=60, p3=70, red=15)
        for url, canal in (("https://chat.whatsapp.com/grupo", "WhatsApp"), ("", "Discord")):
            with self.subTest(canal=canal), patch.dict(app.config, MONITORIA_WHATSAPP_URL=url):
                destino = canais_do_projeto(app.config)["estudo"]["url"]
                capa = self.c.get("/").text
                resultado = self.c.post("/simular", data=dados).text
                for origem, trecho in (
                    ("capa", capa.split('class="actions">')[1].split("</div>")[0]),
                    ("resultado", resultado.split('class="ajuda-nota"')[1].split("</a>")[0]),
                    ("rodape", resultado.split('class="fim-convite"')[1].split("</footer>")[0]),
                ):
                    self.assertIn(f'data-origem-monitoria="{origem}"', trecho)
                    self.assertIn(f'href="{destino}"', trecho)
                    self.assertIn(canal, trecho)
                    self.assertIn('rel="noopener noreferrer"', trecho)

    def test_sem_grupos_ativos_nao_ha_convite_falso(self):
        with patch.dict(app.config, MONITORIA_WHATSAPP_URL="", CANAIS_EDITORIAIS_INDISPONIVEIS={"discord"}):
            for pagina in (self.c.get("/"), self.c.post("/simular", data=dict(modo="boletim", nota="70"))):
                self.assertEqual(pagina.status_code, 200)
                self.assertNotIn("data-grupo-monitoria", pagina.text)
                self.assertNotIn('class="ajuda-nota"', pagina.text)
                self.assertIn('href="/sobre#colaborar"', pagina.text.split("<footer")[1])

    def test_rodape_compartilhado_mantem_acoes_locais(self):
        for rota in ("/", "/inicio", "/simular", "/sobre", "/planejar", "/dados", "/agenda", "/guias"):
            with self.subTest(rota=rota):
                html = self.c.get(rota).text
                self.assertEqual(html.count("<footer"), 1)
                rodape = html.split("<footer")[1]
                self.assertIn("monitoria gratuita", rodape)
                self.assertIn('href="#conteudo"', rodape)
                self.assertIn('href="/simular"', rodape)
                self.assertIn('href="/?explorar=1#cursos"', rodape)
                if rota in ("/sobre", "/planejar"):
                    self.assertIn('class="mp-local-abrir"', rodape)
                    self.assertIn("data-baixar-local", rodape)

    def test_apoio_oferece_alternativa_direta_sem_duplicar_quando_whatsapp_cai(self):
        def ajuda():
            return self.c.get("/estudar/apoio").text.split('aria-labelledby="or-humano"', 1)[1].split("</section>", 1)[0]
        html = ajuda()
        self.assertIn("Entrar no grupo do WhatsApp", html)
        self.assertIn("Entrar pelo Discord", html)
        self.assertIn("Não envie boletim, documentos ou senhas", html)
        self.assertNotIn("forms.gle", html)
        with patch.dict(app.config, MONITORIA_WHATSAPP_URL=""):
            html = ajuda()
        self.assertNotIn("Entrar pelo Discord", html)
        self.assertEqual(html.count(CADASTRO_EDITORIAL["discord"].destino_publico), 1)

    def test_convite_invalido_tem_fallback_real_sem_alegar_whatsapp(self):
        for valor in ("", "http://exemplo.test/convite", "https://exemplo.test/outro"):
            with patch.dict(app.config, MONITORIA_WHATSAPP_URL=valor):
                landing = self.c.get("/").text
                principal = landing.split('<section class="lp-monitoria"',1)[1].split('</section>',1)[0]
                self.assertIn('Abrir convite do Discord',principal)
                self.assertNotIn("Entrar no grupo do WhatsApp",principal)
                self.assertNotIn("tente o Discord",principal)
                apoio = self.c.get("/estudar/apoio").text
                self.assertIn(CADASTRO_EDITORIAL["discord"].destino_publico,apoio)
                self.assertNotIn("chat.whatsapp.com/",apoio)

    def test_credenciais_anteriores_ou_falta_de_grupo_nao_criam_canal(self):
        with patch.dict(app.config, MONITORIA_WHATSAPP_URL="", MONITORIA_CONTATO_URL="",
                        CANAIS_EDITORIAIS_INDISPONIVEIS={"discord","instagram","threads"}):
            m = canais_do_projeto(app.config)
            self.assertEqual(m["estudo"]["id"],"sobre")
            self.assertIsNone(m["discord"])
            self.assertIsNone(m["instagram"])
            for url in ("/","/estudar","/estudar/apoio","/sobre"):
                r=self.c.get(url)
                self.assertEqual(r.status_code,200)
                self.assertNotIn("chat.whatsapp.com",r.text)
                self.assertNotIn("discord.gg",r.text)
            principal=self.c.get("/").text.split('<section class="lp-monitoria"',1)[1].split('</section>',1)[0]
            self.assertNotIn("data-grupo-monitoria",principal)
            self.assertIn('/sobre#colaborar',principal)
