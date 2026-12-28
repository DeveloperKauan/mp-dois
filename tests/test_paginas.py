"""Todas as páginas públicas: abrem, têm navegação e levam a lugares que existem. Sem rede e sem dados pessoais."""
from collections import Counter
from functools import lru_cache
from html.parser import HTMLParser
import re
import unittest
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

from app import app

ORIGEM = "https://mp-dois.onrender.com"
MEDICINA_BAURU = "6a1ee0bdb1bc744f"
PSICOLOGIA_USP = "c1b4f548dfc53212"
PAGINAS = (
    "/", "/inicio", "/cursos-e-vagas", f"/ofertas/2026/{PSICOLOGIA_USP}", "/cursos-e-vagas?aba=chamadas",
    "/calculadora", "/analises", "/analises/30-acertos-em-2025", "/monitoria", "/novidades", "/agenda", "/sobre",
    "/estudar", "/estudar/provas", "/estudar/redacao", "/estudar/edital", "/formulario",
    f"/salvos?ids={PSICOLOGIA_USP},{MEDICINA_BAURU}", "/cursos-e-vagas/medicina", "/provas-anteriores",
    "/provao-paulista", "/guia-vestibulares", "/calculadora/enem-sisu", "/nota-de-corte-provao-paulista",
)
# Endereços do site anterior: cada um precisa cair na página que assumiu o assunto.
ANTIGOS = {
    "/simular": "/calculadora", "/planejar": "/calculadora", "/meu-resultado": "/analises", "/desempenho": "/analises",
    "/guias": "/estudar", "/guia-do-provao": "/estudar", "/biblioteca": "/estudar/provas", "/cartilhas": "/estudar/provas",
    "/redacoes": "/estudar/redacao", "/visualizador_pdf": "/estudar/edital", "/provao-2026": "/agenda",
    "/chamadas-anteriores": "/cursos-e-vagas", "/links": "/monitoria", "/estudar/apoio": "/monitoria",
}
# Páginas que hoje são um trecho de outra: o endereço antigo abre a página nova já no trecho.
JUNTAS = {
    "/nota-final": "/analises#boletim", "/simular?modo=boletim": "/analises#boletim", "/salvos": "/inicio#salvos",
    "/dados": "/sobre#fontes", "/estudar/leituras": "/cursos-e-vagas#como-ler", "/blog": "/cursos-e-vagas#como-ler",
    "/estudar/vestibulares": "/estudar/edital#vestibulares", "/vestibulares": "/estudar/edital#vestibulares",
}


class Leitor(HTMLParser):
    def __init__(self, texto):
        super().__init__()
        self.ids, self.links, self.titulos, self.sem_nome = Counter(), set(), 0, []
        self.feed(texto)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids[a["id"]] += 1
        if tag == "a" and a.get("href"):
            self.links.add(a["href"])
        if tag == "h1":
            self.titulos += 1
        if tag == "img" and "alt" not in a:
            self.sem_nome.append(a.get("src"))

    handle_startendtag = handle_starttag


class PaginasTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_toda_pagina_abre_com_menu_titulo_e_rodape(self):
        for rota in PAGINAS:
            with self.subTest(rota=rota):
                r = self.c.get(rota)
                self.assertEqual(r.status_code, 200)
                pagina = Leitor(r.text)
                self.assertEqual(pagina.titulos, 1)
                self.assertEqual([i for i, n in pagina.ids.items() if n > 1], [])
                self.assertEqual(pagina.sem_nome, [])
                self.assertIn('aria-label="Navegação principal"', r.text)
                self.assertIn('href="#conteudo"', r.text)
                self.assertEqual(r.text.count("<footer"), 1)
                self.assertIn('lang="pt-BR"', r.text)

    def test_a_monitoria_fica_a_um_toque_de_qualquer_pagina(self):
        for rota in PAGINAS:
            with self.subTest(rota=rota):
                html = self.c.get(rota).text
                topo = html.split('<header class="topo"', 1)[1].split("</header>", 1)[0]
                barra = html.split('<nav class="barra"', 1)[1].split("</nav>", 1)[0]
                self.assertIn('href="/monitoria"', topo)
                self.assertIn('href="/monitoria"', barra)
                self.assertRegex(html, r'data-grupo-monitoria|data-abre="levar"')

    def test_cursos_e_estimativa_tem_o_mesmo_nome_nos_menus_e_no_atalho_da_capa(self):
        html = self.c.get("/").text
        for menu in ("barra", "rotas"):
            trecho = re.search(rf'(?s)<nav class="{menu}".*?</nav>', html).group()
            for endereco, nome in (("/cursos-e-vagas", "Cursos"), ("/calculadora", "Estimativa")):
                self.assertRegex(trecho, rf'(?s)<a href="{endereco}"[^>]*>(?:(?!</a>).)*\b{nome}\b', menu)
        self.assertRegex(html, r'(?s)<nav class="miolo atalhos-provas".*?<a href="/calculadora">(?:(?!</a>).)*Estimativa da nota')

    def test_a_pagina_inicial_guarda_as_partes_e_a_ordem_aprovadas(self):
        """Dar mais espaço a uma parte não é motivo para tirar outra nem para criar uma nova."""
        miolo = re.search(r'(?s)<main.*?</main>', self.c.get("/").text).group()
        self.assertEqual(re.findall(r'<section class="secao[^"]*" id="([\w-]+)"', miolo), ["projeto", "simulador", "cursos", "prazos", "monitoria"])
        for endereco in ("/provao-paulista", "/calculadora", "/calculadora/enem-sisu", "/provas-anteriores", "/guia-vestibulares", "/cursos-e-vagas",
                         "/nota-de-corte-provao-paulista", "/agenda", "/monitoria", "/estudar"):
            self.assertRegex(miolo, rf'href="{endereco}["?#]', endereco)

    def test_a_pagina_inicial_nao_tem_link_solto(self):
        """O que leva a outra página é botão ou tira. Link sublinhado, só dentro de uma frase."""
        miolo = re.search(r'(?s)<main.*?</main>', self.c.get("/").text).group()
        self.assertNotRegex(miolo, r'class="(?:[^"]* )?elo[ "]')
        cursos = miolo.split('id="cursos"', 1)[1].split("</section>", 1)[0]
        self.assertRegex(cursos, r'(?s)<a class="tira [^"]*" href="/cursos-e-vagas">(?:(?!</a>).)*</a>\s*</div>$')

    def test_o_botao_do_topo_busca_curso_e_no_painel_marca_a_pagina(self):
        for rota, endereco, nome in (("/", "/cursos-e-vagas", "Buscar curso"), ("/agenda", "/cursos-e-vagas", "Buscar curso"),
                                     ("/inicio", "/inicio", "Meu curso")):
            topo = re.search(r'(?s)<header class="topo">.*?</header>', self.c.get(rota).text).group()
            self.assertRegex(topo, rf'(?s)<a class="meu-curso" href="{endereco}" data-meu-curso[ >].*?data-meu-curso-nome>{nome}<', rota)

    def test_o_que_dobra_no_celular_chega_aberto(self):
        """Só o script fecha essas partes. Quem está sem ele continua vendo tudo."""
        for rota in PAGINAS:
            with self.subTest(rota=rota):
                dobras = re.findall(r"<details[^>]*\bdata-dobra-celular\b[^>]*>", self.c.get(rota).text)
                self.assertTrue(dobras)
                self.assertEqual([d for d in dobras if not d.endswith(" open>")], [])

    def test_links_e_ancoras_existem(self):
        @lru_cache(maxsize=None)
        def carregar(rota):
            pedir = self.c.head if rota.startswith("/static/") else self.c.get
            with pedir(rota, follow_redirects=True) as r:
                html = r.text if r.mimetype == "text/html" and not rota.startswith("/static/") else ""
                return r.status_code, Leitor(html)

        falhas = []
        for rota in (*PAGINAS, "/prepara", f"/ofertas/2026/{MEDICINA_BAURU}", "/cursos-e-vagas?q=SEMRESULTADO",
                     "/cursos-e-vagas?aba=chamadas&oferta=USP+55071%2F4", "/novidades?vestibular=unesp",
                     "/rota-inexistente"):
            for href in sorted(carregar(rota)[1].links):
                destino = urlsplit(urljoin(ORIGEM + rota, href))
                if destino.scheme != "https" or destino.netloc != urlsplit(ORIGEM).netloc:
                    continue
                caminho = destino.path + ("?" + destino.query if destino.query else "")
                status, pagina = carregar(caminho)
                if status != 200 and caminho != rota:
                    falhas.append(f"{rota} leva a {href}: HTTP {status}")
                elif destino.fragment and not caminho.startswith("/static/") and unquote(destino.fragment) not in pagina.ids:
                    falhas.append(f"{rota} leva a {href}: a âncora não existe")
        self.assertFalse(falhas, "\n" + "\n".join(falhas))

    def test_enderecos_antigos_levam_a_pagina_nova(self):
        for antigo, novo in ANTIGOS.items():
            with self.subTest(antigo=antigo):
                r = self.c.get(antigo)
                self.assertIn(r.status_code, (301, 302, 303))
                self.assertEqual(urlsplit(r.location).path, novo)
                self.assertFalse(urlsplit(r.location).fragment)  # o navegador reaproveita a âncora original
                self.assertEqual(self.c.get(r.location).status_code, 200)

    def test_pagina_juntada_abre_no_trecho_certo(self):
        for antigo, novo in JUNTAS.items():
            with self.subTest(antigo=antigo):
                r = self.c.get(antigo)
                self.assertIn(r.status_code, (301, 302))
                self.assertEqual(r.location, novo)
                pagina, ancora = novo.split("#")
                self.assertEqual(Leitor(self.c.get(pagina).text).ids[ancora], 1)

    def test_links_que_circulam_nas_redes_abrem_os_cursos(self):
        for antigo, esperado in (
            ("/?explorar=1", {}), ("/?explorar=1&ordem=concorridos&uni=USP", {"uni": ["USP"]}),
            ("/?q=medicina+bauru", {"q": ["medicina bauru"]}), ("/?turno=Noite", {"turno": ["Noite"]}),
        ):
            with self.subTest(antigo=antigo):
                r = self.c.get(antigo)
                self.assertEqual(r.status_code, 302)
                destino = urlsplit(r.location)
                self.assertEqual(destino.path, "/cursos-e-vagas")
                for campo, valor in esperado.items():
                    self.assertEqual(parse_qs(destino.query)[campo], valor)
                self.assertEqual(self.c.get(r.location).status_code, 200)
        self.assertIn(f"/ofertas/2026/{MEDICINA_BAURU}", self.c.get(f"/?curso={MEDICINA_BAURU}").location)
        self.assertIn('id="cursos"', self.c.get("/inicio").text)

    def test_erro_mostra_caminhos_e_nao_fica_guardado(self):
        for caminho in ("/endereco-errado", "/ofertas/2026/errada", "/estudar/materia-que-nao-existe"):
            r = self.c.get(caminho)
            self.assertEqual(r.status_code, 404)
            self.assertEqual(r.headers["X-Robots-Tag"], "noindex")
            self.assertIn("no-store", r.headers["Cache-Control"])
            self.assertIn("<title>Página não encontrada", r.text)
            self.assertIn('action="/cursos-e-vagas#resultado"', r.text)
            self.assertIn('href="/monitoria"', r.text)
        api = self.c.get("/api/nao-existe")
        self.assertEqual(api.status_code, 404)
        self.assertTrue(api.is_json)

    def test_nenhum_endereco_gerado_carrega_nota_ou_acertos(self):
        for rota in PAGINAS:
            for href in Leitor(self.c.get(rota).text).links:
                campos = parse_qs(urlsplit(href).query).keys()
                self.assertFalse(campos & {"p1", "p2", "p3", "red", "nota", "acertos", "pontos", "meta"}, f"{rota}: {href}")

    def test_rolagem_nunca_fica_presa(self):
        """Pedido do Kauan: a página anda sempre que a pessoa rola."""
        for rota in PAGINAS:
            for folha in re.findall(r'href="/static/(mp/[^"?]+\.css)', self.c.get(rota).text):
                css = (app.static_folder + "/" + folha)
                with open(css, encoding="utf-8") as arquivo:
                    self.assertNotRegex(arquivo.read(), r"scroll-snap-type:\s*y|height:\s*[2-9]\d\dvh")


if __name__ == "__main__":
    unittest.main()
