"""Jornada integrada: busca, devolutiva, simulados e erros em Chromium."""
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 850}, is_mobile=largura < 768,
                         has_touch=largura < 768, java_script_enabled=js, reduced_motion="reduce")
    pasta = os.environ.get("CARTAZ_ARTEFATOS")
    erros = []
    p.on("pageerror", lambda exc: erros.append(str(exc)))
    def tela(nome):
        assert p.evaluate("document.documentElement.scrollWidth") <= largura, (nome, largura)
        if pasta:
            p.screenshot(path=str(Path(pasta) / f"{nome}-{largura}.png"), full_page=nome in ("Home", "Provas"))

    p.goto(base)
    expect(p.get_by_role("button", name="Buscar vagas")).to_be_visible()
    tela("Home")
    p.get_by_label("Curso, cidade ou faculdade").fill("Estatística São Carlos")
    p.get_by_role("button", name="Buscar vagas").click()
    expect(p.get_by_role("heading", name="Cursos e notas")).to_be_visible()
    ficha = p.locator("#consulta-cursos li").filter(has_text="Estatística e Ciência de Dados").first
    # A lista não anuncia chamada ou demanda geral como resultado do estudante.
    expect(ficha.get_by_text("4ª chamada", exact=True)).to_have_count(0)
    nome = ficha.locator(".nome-oferta")
    nome.focus()
    p.keyboard.press("Enter")
    p.wait_for_url("**/ofertas/2026/**")
    assert urlsplit(p.url).path.startswith("/ofertas/")
    expect(p.locator("#historico").get_by_text("4ª chamada", exact=True)).to_be_visible()
    p.get_by_role("link", name="Conferir meu resultado").click()
    painel = p.locator("#notas")
    painel.get_by_label("Qual resultado você tem?").select_option("acertos_2025")
    painel.get_by_label("Meu resultado", exact=True).fill("30")
    anterior = urlsplit(p.url).path
    with p.expect_response(lambda r: r.request.method == "POST") as recebido:
        painel.get_by_role("button", name="Conferir meu resultado").click()
    assert recebido.value.headers["cache-control"] == "private, no-store"
    assert urlsplit(p.url).path == anterior
    expect(painel.get_by_text("47,45%", exact=True)).to_be_visible()
    expect(painel.get_by_text("Sem dados para prever", exact=True)).to_be_visible()
    tela("Curso")
    p.goto(base + "/estudar/provas")
    expect(p.get_by_role("link", name="Abrir caderno (PDF): 3ª série, 1º dia")).to_be_visible()
    p.locator("label[for=prova-serie-2]").click()
    expect(p.get_by_role("link", name="Abrir caderno (PDF): 2ª série, 1º dia")).to_be_visible()
    expect(p.get_by_role("link", name="Abrir caderno (PDF): 3ª série, 1º dia")).to_have_count(0)
    assert p.locator("iframe").count() == 0
    tela("Provas")
    p.goto(base + "/cursos-e-vagas?q=curso-que-nao-existe-5356")
    expect(p.get_by_role("heading", name="Nenhuma oferta encontrada")).to_be_visible()
    expect(p.get_by_role("link", name="Limpar busca")).to_be_visible()
    tela("Sem resultado")
    assert p.goto(base + "/pagina-que-nao-existe").status == 404
    expect(p.get_by_role("link", name="Voltar ao início")).to_be_visible()
    tela("Página não encontrada")
    p.goto(base + "/calculadora?modo=final")
    for campo, valor in (("p1", "66"), ("p2", "67"), ("p3", "68"), ("red", "15,5")):
        p.locator(f"[name={campo}]").fill(valor)
    with p.expect_response(lambda r: r.request.method == "POST") as envio:
        p.get_by_role("button", name="Calcular estimativa de 2025").click()
    assert envio.value.headers["cache-control"] == "private, no-store"
    assert not urlsplit(envio.value.url).query and not urlsplit(p.url).query
    assert urlsplit(p.url).fragment == "resultado"
    expect(p.locator(".nota-sua")).to_be_in_viewport()

    if js:
        menu = p.locator(".mp-menu summary")
        menu.focus()
        p.keyboard.press("Enter")
        p.keyboard.press("Tab")
        p.keyboard.press("Escape")
        expect(menu).to_be_focused()
        assert not p.locator(".mp-menu").evaluate("m => m.open")
    p.locator("footer").get_by_role("link", name="Falar com a equipe do Meu Provão").click()
    expect(p.locator("#or-projeto")).to_be_focused()
    p.goto(base + "/provao-2026")
    p.get_by_role("link", name="Conferir as regras no edital").click()
    expect(p.locator(".mesa-material-conteudo#edital")).to_be_visible()
    p.goto(base + "/calculadora")
    p.get_by_role("link", name="Fontes e método").click()
    expect(p.locator("#titulo-fontes")).to_be_in_viewport()
    p.goto(base + "/redacoes")
    if js:
        p.get_by_role("button", name="Buscar exemplos").click()
        expect(p.locator("#redacoesStatus")).to_contain_text("Não foi possível")
    expect(p.locator("#treino-autoral")).to_be_visible()
    p.get_by_text("Abrir checklist de revisão", exact=True).click()
    caixa = p.locator(".checklist-redacao input").first
    caixa.check()
    expect(caixa).to_be_checked()
    p.get_by_role("link", name="Conferir as regras da minha edição").click()
    expect(p.locator(".mesa-material-conteudo#edital")).to_be_visible()
    assert not erros, erros
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        cfg = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        browser = pw.chromium.launch(**cfg)
        for largura, js in ((320, False), (390, True), (1280, True)):
            verificar(browser, sys.argv[1].rstrip("/"), largura, js)
        browser.close()
    print("Cartaz: 320/390/1280 px, busca e comparação no curso, série sem JS, estados vazios e 404.")
