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
