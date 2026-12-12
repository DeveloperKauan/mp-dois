"""Jornada e identidade compartilhada em Chromium; use um servidor Flask local."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 850},
                         java_script_enabled=js, is_mobile=largura < 768,
                         has_touch=largura < 768, reduced_motion="reduce")
    p.route("**/redacao/listar?**", lambda r: r.fulfill(json=[
        {"tema": "Exemplo de teste", "vestibular": "provao", "ano": 2025,
         "nota_total": 12, "feedback_geral": "<b>comentário de teste</b>",
         "arquivo_url": "mailto:teste@example.org"},
    ]))
    erros = []
    p.on("pageerror", lambda exc: erros.append(str(exc)))
    for rota in ("/", "/analises?ano=2025&acertos=30", "/cursos-e-vagas?q=USP+São+Carlos",
                 "/chamadas-anteriores", "/calculadora", "/cartilhas", "/provao-2026",
                 "/links", "/sobre", "/vestibulares", "/blog", "/redacoes",
                 "/visualizador_pdf", "/formulario"):
        assert p.goto(base + rota, wait_until="domcontentloaded").ok, rota
        expect(p.locator(".mp-logo")).to_be_visible()
        expect(p.locator(".mp-rodape")).to_be_visible()
        assert p.locator("#conteudo").count() == 1, rota
        largura_doc = p.evaluate("document.documentElement.scrollWidth")
        assert largura_doc <= largura, (rota, largura, largura_doc)
        assert p.locator(".mp-menu").evaluate("(el) => !el.open"), rota
    p.locator(".mp-menu summary").focus()
    p.keyboard.press("Enter")
    expect(p.locator(".mp-menu").get_by_role("link", name="Sobre o projeto")).to_be_visible()
    p.keyboard.press("Enter")
    if largura <= 992:
        p.locator(".mp-menu summary").click()
        p.locator(".mp-menu").get_by_role("link", name="Calculadora", exact=True).click()
    else:
        p.get_by_role("navigation", name="Ferramentas do estudante").get_by_role("link", name="Calculadora", exact=True).click()
    expect(p.get_by_label("Qual é sua trajetória?")).to_have_value("")
    if largura <= 992:
        p.locator(".mp-barra").get_by_role("link", name="Buscar", exact=True).click()
    else:
        p.get_by_role("navigation", name="Ferramentas do estudante").get_by_role("link", name="Cursos e notas", exact=True).click()
    p.get_by_role("link", name="Buscar nas chamadas de 2026").click()
    expect(p.get_by_role("heading", name="Até que chamada chegou seu curso?")).to_be_visible()
    expect(p.locator("table").first).to_be_hidden()
    p.get_by_label("Curso, instituição ou código").fill("USP 55071/4")
    p.get_by_role("button", name="Buscar nas listas").click()
    expect(p.get_by_text("4ª chamada", exact=True)).to_be_visible()
    p.get_by_role("combobox", name="Grupo", exact=True).select_option("B")
    p.get_by_role("button", name="Buscar nas listas").click()
    assert "55071" in p.url
    expect(p.get_by_text("3ª chamada", exact=True)).to_be_visible()
    p.goto(base + "/chamadas-anteriores?oferta=engenharia")
    expect(p.get_by_role("heading", name="Escolha a oferta que você quer consultar")).to_be_visible()
    expect(p.locator(".lista-chamadas").get_by_role("link").first).to_be_visible()
    p.goto(base + "/vestibulares")
    p.get_by_role("navigation", name="Vestibulares neste guia").get_by_role("link", name="Fuvest").click()
    assert urlsplit(p.url).fragment == "panel-fuvest"
    expect(p.locator("#panel-fuvest")).to_be_visible()
    if js:
        expect(p.locator("#panel-enem")).to_be_hidden()
        p.goto(base + "/redacoes?vestibular=provao&ano=2025")
        p.get_by_role("button", name="Buscar exemplos").click()
        expect(p.get_by_role("heading", name="Exemplo de teste")).to_be_visible()
        expect(p.get_by_text("<b>comentário de teste</b>", exact=True)).to_be_visible()
        assert p.get_by_role("link", name="Abrir redação").count() == 0
    assert not erros, erros
    p.close()


if __name__ == "__main__":
    url = sys.argv[1].rstrip("/")
    with sync_playwright() as pw:
        opts = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        b = pw.chromium.launch(**opts)
        for largura, js in ((320, False), (390, True), (1280, True)):
            verificar(b, url, largura, js)
        b.close()
    print("Identidade e navegação: 14 rotas, 320/390/1280 px, incluindo menu por teclado e sem JS.")
