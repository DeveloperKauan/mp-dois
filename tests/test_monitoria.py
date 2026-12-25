"""O site existe para levar ao cursinho gratuito: o convite é um só, é honesto e nunca aponta para um grupo fora do ar."""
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

    def test_o_primeiro_botao_da_capa_faz_a_carteirinha_e_ela_leva_ao_grupo(self):
        html = self.c.get("/").text
        primeiro = re.search(r'<main.*?(<a class="bt[^>]*>)', html, re.S).group(1)
        for parte in ('href="/monitoria"', 'data-abre="turma"', 'data-origem="capa"'):
            self.assertIn(parte, primeiro)
        carteirinha = html.split('id="turma"', 1)[1].split("</dialog>", 1)[0]
        self.assertRegex(carteirinha, rf'href="{WHATSAPP}"[^>]*data-turma-ir')

    def test_o_botao_do_grupo_so_aparece_no_ultimo_passo(self):
        """Pedido do Kauan: nada de link de WhatsApp espalhado. O botão verde fica dentro das folhas, depois das perguntas."""
        for rota in ("/", "/calculadora", "/cursos-e-vagas", "/estudar", "/sobre", "/novidades", f"/ofertas/2026/{PSICOLOGIA_USP}"):
            fora = re.sub(r"<dialog.*?</dialog>", "", self.c.get(rota).text, flags=re.S)
            self.assertNotIn(WHATSAPP, fora, rota)
            self.assertNotIn("bt-zap", fora, rota)

    def test_a_monitoria_e_apresentada_como_cursinho(self):
        capa, pagina = self.c.get("/").text, self.c.get("/monitoria").text
        for texto in ("Cursinho", "dão aula", "resolvem questões", "O que é o Meu Provão?"):
            self.assertIn(texto, capa)
        for alvo in re.findall(r'href="/monitoria#(\w+)"', capa):
            self.assertIn(f'id="{alvo}"', pagina, alvo)
        for parte in ("aulas", "questoes", "redacao", "duvidas", "curso", "matricula"):
            self.assertIn(f'id="{parte}"', pagina)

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
        for rota, numero, fonte in (("/", "+200 alunos aprovados em 2026", "O número de aprovados é do balanço do próprio projeto."),
                                    ("/monitoria", "200 alunos que passaram pela nossa monitoria foram aprovados.",
                                     "Segundo o balanço informado pelo Meu Provão.")):
            html = self.c.get(rota).text
            texto = " ".join(re.sub(r"<[^>]+>", " ", html).split())
            self.assertIn(numero, texto, rota)
            self.assertIn(fonte, texto, rota)
            self.assertNotRegex(html.casefold(), r"garantimos|aprovação garantida|vagas limitadas|última chance")

    def test_quem_somos_abre_a_pagina_do_projeto_na_aba_monitoria(self):
        capa, sobre = self.c.get("/").text, self.c.get("/sobre").text
        self.assertRegex(capa, r'(?s)<a class="q-fecho[^"]*" href="/sobre">.*?<b>Quem somos</b>')
        for menu in ('topo-monitoria" href="/monitoria"', 'barra-monitoria" href="/monitoria"'):
            self.assertIn(menu + ' aria-current="true"', sobre)

    def test_a_mensagem_pronta_pede_para_nao_mandar_documentos(self):
        for rota in ("/", "/monitoria", "/calculadora"):
            self.assertIn("Não mande RG, CPF, boletim ou senha", self.c.get(rota).text, rota)
        self.assertIn("O formulário de dúvidas não está disponível sem login", self.c.get("/monitoria").text)
        self.assertNotIn("forms.gle", self.c.get("/monitoria").text)

    def test_aulas_de_todas_as_materias_e_horario_so_no_grupo(self):
        """O Kauan confirmou as matérias. Dia e hora saem no grupo, então o site não publica nenhum."""
        for rota in ("/", "/monitoria"):
            texto = re.sub(r"<[^>]+>", " ", self.c.get(rota).text.split("<main", 1)[1].split("</main>", 1)[0])
            self.assertIn("aula de todas as matérias", texto, rota)
            self.assertRegex(texto, r"dias e horários a gente manda no grupo", rota)
            self.assertNotRegex(texto, r"(?i)\baulas?\b[^.?]{0,60}\b(segunda|terça|quarta|quinta|sexta|sábado|domingo|\d{1,2}h)\b", rota)
        self.assertIn("onde saem os dias e horários das aulas", self.c.get("/").text)  # a carteirinha, ao lado do botão do grupo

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
