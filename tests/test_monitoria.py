"""O site existe para levar à monitoria: o convite está em toda parte, é honesto e nunca aponta para um grupo fora do ar."""
import re
import unittest
from unittest.mock import patch

from app import app
from canais_editoriais import canais_do_projeto
from recursos_editoriais import CADASTRO_EDITORIAL

GRUPO = r'<a[^>]*data-grupo-monitoria[^>]*>'
WHATSAPP = CADASTRO_EDITORIAL["whatsapp"].destino_publico
DISCORD = CADASTRO_EDITORIAL["discord"].destino_publico
SEM_GRUPO = dict(MONITORIA_WHATSAPP_URL="", CANAIS_EDITORIAIS_INDISPONIVEIS={"discord"})
PSICOLOGIA_USP = "c1b4f548dfc53212"


class MonitoriaTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def grupos(self, html):
        return re.findall(GRUPO, html)

    def test_o_primeiro_botao_da_capa_abre_o_grupo(self):
        html = self.c.get("/").text
        primeiro = re.search(r'<main.*?(<a class="bt[^>]*>)', html, re.S).group(1)
        self.assertIn(f'href="{WHATSAPP}"', primeiro)
        self.assertIn('data-origem-monitoria="capa"', primeiro)

    def test_links_do_grupo_nao_entregam_a_pagina_de_origem(self):
        for rota in ("/", "/monitoria", "/calculadora", "/estudar", f"/ofertas/2026/{PSICOLOGIA_USP}", "/inicio", "/novidades"):
            grupos = self.grupos(self.c.get(rota).text)
            self.assertTrue(grupos, rota)
            for link in grupos:
                self.assertIn('rel="noopener noreferrer"', link)
                self.assertIn('target="_blank"', link)
                self.assertRegex(link, r'data-origem-monitoria="(capa|home|resultado|rodape|estudar|curso|painel)"')
                self.assertRegex(link, r'href="https://(chat\.whatsapp\.com|discord\.gg)/[^?"#]+"')

    def test_o_numero_de_aprovados_vem_com_a_fonte(self):
        for rota in ("/", "/monitoria"):
            html = self.c.get(rota).text
            texto = " ".join(re.sub(r"<[^>]+>", " ", html).split())
            self.assertEqual(texto.count("passaram pela nossa monitoria"), 1, rota)
            self.assertRegex(texto, r"200 alunos que passaram pela nossa monitoria foram aprovados(?: em 2026)?\. "
                                    r"Segundo o balanço informado pelo Meu Provão\.")
            self.assertNotRegex(html.casefold(), r"garantimos|aprovação garantida|vagas limitadas|última chance")

    def test_a_mensagem_pronta_pede_para_nao_mandar_documentos(self):
        for rota in ("/", "/monitoria", "/calculadora"):
            self.assertIn("Não mande RG, CPF, boletim ou senha", self.c.get(rota).text, rota)
        self.assertIn("O formulário de dúvidas não está disponível sem login", self.c.get("/monitoria").text)
        self.assertNotIn("forms.gle", self.c.get("/monitoria").text)

    def test_sem_whatsapp_o_discord_assume(self):
        for valor in ("", "http://chat.whatsapp.com/convite", "https://exemplo.test/grupo", "https://a:b@chat.whatsapp.com/x"):
            with self.subTest(valor=valor), patch.dict(app.config, MONITORIA_WHATSAPP_URL=valor):
                for rota in ("/", "/monitoria", "/calculadora"):
                    html = self.c.get(rota).text
                    self.assertNotRegex(html, r"chat\.whatsapp\.com|grupos? do WhatsApp|abrir o WhatsApp", rota)
                    self.assertNotIn("Prefiro o Discord", html)  # ele já é o botão principal
                    self.assertIn(DISCORD, html)

    def test_sem_nenhum_grupo_o_site_nao_finge_um_convite(self):
        with patch.dict(app.config, SEM_GRUPO):
            for rota in ("/", "/monitoria", "/inicio", "/calculadora", "/estudar", "/sobre", f"/ofertas/2026/{PSICOLOGIA_USP}"):
                r = self.c.get(rota)
                self.assertEqual(r.status_code, 200, rota)
                self.assertFalse(self.grupos(r.text), rota)
                self.assertNotRegex(r.text, r"chat\.whatsapp\.com|discord\.gg", rota)
                self.assertIn('href="/monitoria#contatos"', r.text, rota)
            self.assertIn('id="contatos"', self.c.get("/monitoria").text)
            self.assertIn("O grupo está indisponível agora", self.c.get("/monitoria").text)
            capa = self.c.get("/").text.split("<main", 1)[1].split("</main>", 1)[0]
            self.assertNotRegex(re.sub(r"<[^>]+>", " ", capa), r"(?i)\bgrupos?\b(?! [ABC])")

    def test_canais_que_sairam_do_ar_somem(self):
        with patch.dict(app.config, MONITORIA_WHATSAPP_URL="", MONITORIA_CONTATO_URL="",
                        CANAIS_EDITORIAIS_INDISPONIVEIS={"discord", "instagram", "threads"}):
            canais = canais_do_projeto(app.config)
        self.assertEqual(canais["estudo"]["id"], "sobre")
        self.assertIsNone(canais["discord"])
        self.assertIsNone(canais["instagram"])


if __name__ == "__main__":
    unittest.main()
