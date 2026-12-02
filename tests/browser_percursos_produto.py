"""Percursos reais do estudante; não grava relatos nem segue destinos externos."""
import os
import re
import sys
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import expect, sync_playwright

PAGINAS = (
    "/", "/planejar", "/cursos-e-vagas", "/cursos-e-vagas?aba=chamadas",
    "/nota-final", "/provao-2026", "/analises", "/calculadora", "/sobre",
    "/estudar", "/estudar/provas", "/estudar/redacao", "/estudar/vestibulares",
    "/estudar/edital", "/estudar/leituras", "/estudar/apoio", "/formulario",
    "/analises/30-acertos-em-2025",
)
ALIASES = {
    "/cartilhas?serie=2": "/estudar/provas",
    "/guia-do-provao?secao=apoio": "/estudar/apoio",
    "/links": "/estudar/apoio", "/blog": "/estudar/leituras",
    "/redacoes": "/estudar/redacao", "/vestibulares": "/estudar/vestibulares",
    "/visualizador_pdf": "/estudar/edital", "/chamadas-anteriores": "/cursos-e-vagas",
}


def conferir(browser, base, largura, js):
    pagina = browser.new_page(viewport={"width": largura, "height": 850},
                               java_script_enabled=js, is_mobile=largura < 700,
                               has_touch=largura < 700, reduced_motion="reduce")
    falhas = []
    pagina.on("pageerror", lambda erro: falhas.append(str(erro)))

    def abrir(rota):
        assert pagina.goto(base + rota, wait_until="load").ok
        pagina.evaluate("document.fonts.ready")
        assert pagina.evaluate("document.documentElement.scrollWidth") <= largura, (rota, largura)
        expect(pagina.get_by_role("main")).to_have_count(1)

    for rota in PAGINAS:
        abrir(rota)
        expect(pagina.locator('a.mp-pular')).to_have_attribute("href", "#conteudo")
        duplicados = pagina.evaluate("""() => {
            const ids = Array.from(document.querySelectorAll('[id]'), el => el.id);
            return ids.filter((id, i) => ids.indexOf(id) !== i);
        }""")
        assert not duplicados, (rota, duplicados)
    for antiga, nova in ALIASES.items():
        abrir(antiga)
        assert urlsplit(pagina.url).path == nova

    abrir("/")
    pagina.get_by_role("navigation", name="Provas e gabaritos de 2025 por série").get_by_role("link", name="3ª série").click()
    assert parse_qs(urlsplit(pagina.url).query) == {"serie": ["3"]}
    pagina.get_by_role("spinbutton", name="1º dia").fill("40")
    pagina.get_by_role("spinbutton", name="2º dia").fill("30")
    pagina.get_by_role("button", name="Calcular meu total").click()
    expect(pagina.locator("#comparacao-simulado")).to_contain_text("70/90")
    expect(pagina.get_by_text("Comece a revisão pelo 2º dia", exact=False)).to_be_visible()
    assert pagina.locator(".posicoes").count() == 0
    assert parse_qs(urlsplit(pagina.url).query) == {"serie": ["3"]}
    pagina.get_by_role("link", name="Montar minha revisão").click()
    expect(pagina.locator("#revisar-simulado")).to_be_in_viewport()

    revisao = pagina.locator("#revisar-simulado")
    questoes = revisao.locator(".provas-questao:visible")
    expect(questoes).to_have_count(2)
    expect(questoes.first).to_contain_text("2º dia · questão 25")
    expect(questoes.first.get_by_role("link", name="Abrir questão 25 no PDF")).to_have_attribute(
        "href", re.compile(r"_351_.*_1\.pdf#page=14$"))
    expect(questoes.first.get_by_text("Alternativa B.")).to_be_hidden()
    questoes.first.get_by_text("Ver uma dica", exact=True).click()
    expect(questoes.first.get_by_text("O que eles já tinham conquistado?", exact=False)).to_be_visible()
    questoes.first.get_by_text("Conferir a resposta explicada", exact=True).click()
    expect(questoes.first.get_by_text("Alternativa B.")).to_be_visible()
    pagina.locator("label[for=prova-serie-1]").click()
    expect(questoes.first).to_contain_text("Física · velocidade e deslocamento")
    expect(questoes.last).to_contain_text("Filosofia · contrato social")
    pagina.locator("label[for=prova-serie-2]").click()
    expect(questoes.first).to_contain_text("Física · Kelvin e Celsius")
    expect(questoes.last).to_contain_text("História · Constituição de 1934")

    abrir("/cursos-e-vagas?q=Medicina+Bauru")
    pagina.locator(".ofertas .nome-oferta").first.click()
    ficha = urlsplit(pagina.url).path
    etapa = pagina.get_by_role("navigation", name="Etapas de Meu caminho")
    expect(etapa.locator('[aria-current="step"]')).to_contain_text("Escolher curso")
    etapa.get_by_role("button", name="Minha prova").click()
    assert urlsplit(pagina.url).path == "/planejar"
    pagina.get_by_label("Qual é sua trajetória?").select_option("regular_2028")
    pagina.get_by_role("button", name="Aplicar trajetória").click()
    pagina.locator("#p1").fill("55")
    pagina.get_by_role("button", name="Atualizar meu cenário").click()
    expect(pagina.locator("#resultado")).to_contain_text("55")
    pagina.locator("#p1").fill("57")
    pagina.locator("#p1").press("Enter")
    assert urlsplit(pagina.url).path == "/planejar"
    expect(pagina.locator("#resultado")).to_contain_text("57 acertos")
    pagina.get_by_role("button", name="Voltar à oferta selecionada").click()
    assert urlsplit(pagina.url).path == ficha
    assert "p1" not in parse_qs(urlsplit(pagina.url).query)
    expect(pagina.locator("#titulo-recorte-cenario")).to_be_visible()

    abrir(ficha)
    pagina.get_by_text("Quantas convocações em cada chamada?", exact=True).click()
    expect(pagina.locator(".ficha-barras")).to_be_visible()
    expect(pagina.locator("#historico")).to_contain_text("1º semestre de 2026")
    pagina.get_by_role("button", name="Acompanhar esta oferta").click()
    expect(pagina.locator(".plan-opcao")).to_contain_text("Medicina")
    assert urlsplit(pagina.url).path == "/nota-final"
    pagina.locator("#boletim summary").click()
    nota = pagina.get_by_role("textbox", name="Nota do boletim (0 a 100)")
    nota.fill("64,75")
    nota.press("Enter")
    expect(pagina.locator("section#acompanhamento")).to_be_in_viewport()
    expect(pagina.locator("section#acompanhamento")).to_contain_text("64,75")
    pagina.get_by_role("button", name="Ver histórico do ingresso 2026").click()
    assert urlsplit(pagina.url).path == ficha and urlsplit(pagina.url).fragment == "historico"
    assert "64" not in urlsplit(pagina.url).query
    pagina.get_by_role("navigation", name="Etapas de Meu caminho").get_by_role("button", name="Acompanhar").click()
    expect(pagina.get_by_role("textbox", name="Nota do boletim (0 a 100)")).to_have_value("64,75")
    pagina.get_by_role("button", name="Ver histórico do ingresso 2026").click()
    pagina.get_by_role("link", name="Comunicar um erro").click()
    expect(pagina.get_by_label("Copie este modelo e complete antes de enviar")).to_have_value(
        f"Oferta: https://mp-dois.onrender.com{ficha}\nO que apareceu no site:\nO que deveria aparecer:\nLink da fonte oficial:"
    )
    expect(pagina.get_by_role("link", name="Entrar no grupo do WhatsApp")).to_have_attribute("href", re.compile(r"^https://chat\.whatsapp\.com/"))
    expect(pagina.get_by_role("link", name="Entrar pelo Discord")).to_have_attribute("href", "https://discord.gg/NFmkM5kNPX")
    expect(pagina.locator("#or-humano + p")).to_contain_text("onde travou")
    expect(pagina.get_by_role("link", name="Abrir Área do Estudante")).to_have_attribute("href", "https://provaopaulistaseriado.vunesp.com.br/aluno")

    abrir("/nota-final")
    buscar = pagina.get_by_role("searchbox", name="Buscar uma opção que você já escolheu")
    buscar.fill("Medicina Bauru")
    if js:
        buscar.press("Enter")
    else:
        pagina.get_by_role("button", name="Buscar opções").click()
    expect(pagina.get_by_role("button", name=re.compile("Adicionar Medicina"))).to_be_visible()

    assert not falhas, falhas
    pagina.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        args = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        navegador = pw.chromium.launch(**args)
        for largura in (320, 1440):
            for js in (False, True):
                conferir(navegador, sys.argv[1].rstrip("/"), largura, js)
        navegador.close()
    print("18 páginas, 8 aliases e jornadas de simulado, ficha/planejamento, ingresso e apoio verificadas em quatro configurações.")
