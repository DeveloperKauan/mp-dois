"""Catálogo pelo caminho do aluno: sem JavaScript por padrão; só fontes locais."""
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


def percurso(browser, base, largura, js, pasta=None):
    page = browser.new_page(viewport={"width": largura, "height": 800},
                            java_script_enabled=js, reduced_motion="reduce")
    roteiro = []
    page.on("request", lambda r: roteiro.append(r.url))
    r = page.goto(base + "/cursos-e-vagas")
    assert r.ok and len(r.body()) <= 35000
    page.evaluate("document.fonts.ready")
    altura = page.evaluate("document.documentElement.scrollHeight")
    if largura == 360:
        assert altura <= 5089, altura  # -40% de 8.482 px (referência em 360 × 800).
    assert page.evaluate("document.documentElement.scrollWidth") <= largura
    if pasta and largura in (360,1280):
        page.screenshot(path=str(pasta / f"catalogo-inicial-{largura}.png"))
    grupo, reserva = (page.get_by_label("Grupo das vagas",exact=True), page.get_by_label("Reserva das vagas"))
    grupo.select_option("B")
    reserva.select_option("PPI")
    page.get_by_role("button",name="Buscar cursos").click()
    page.get_by_role("link",name="Próxima",exact=True).click()
    expect(page.get_by_text("Página 2 de 93",exact=True)).to_be_visible()
    page.get_by_role("link",name="Anterior",exact=True).click()
    expect(grupo).to_have_value("B")
    termo = page.get_by_label("Curso, cidade ou instituição")
    termo.fill("medicina bauru")
    page.get_by_role("button",name="Buscar cursos").click()
    linha = page.locator("#oferta-6a1ee0bdb1bc744f")
    expect(linha.locator(".catalogo-vagas")).to_have_text("PPI1 vaga")
    page.get_by_role("link",name="Remover Reserva: PPI").click()
    expect(reserva).to_have_value("")
    expect(linha.locator(".catalogo-vagas div")).to_have_count(2)
    expect(linha.locator(".catalogo-vagas dt")).to_have_text(["EP","PPI"])
    expect(linha.locator(".catalogo-vagas dd")).to_have_text(["1 vaga","1 vaga"])
    if pasta and largura in (360,1280):
        page.screenshot(path=str(pasta / f"catalogo-selecao-{largura}.png"))
    nome = linha.locator(".nome-oferta")
    if js:
        convite = linha.get_by_text("Abrir ficha do curso",exact=False)
        convite.scroll_into_view_if_needed()
        caixa = convite.bounding_box()
        page.mouse.click(caixa["x"]+caixa["width"]/2,caixa["y"]+caixa["height"]/2)
    else:
        nome.focus()
        page.keyboard.press("Enter")
    page.wait_for_url("**/ofertas/2026/6a1ee0bdb1bc744f*")
    assert urlsplit(page.url).path == "/ofertas/2026/6a1ee0bdb1bc744f"
    expect(page.locator("#historico")).to_contain_text("2026")
    page.get_by_role("link",name="Voltar aos cursos", exact=False).click()
    expect(grupo).to_have_value("B")
    expect(termo).to_have_value("medicina bauru")
    page.get_by_text("Mais filtros e ordenação",exact=True).click()
    page.get_by_label("Campus",exact=True).fill("São Carlos")
    page.get_by_role("button",name="Buscar cursos").click()
    expect(page.get_by_role("heading",name="Nenhuma oferta encontrada")).to_be_visible()
    page.get_by_role("link",name="Remover Campus: São Carlos").click()
    expect(linha).to_be_visible()
    expect(termo).to_have_value("medicina bauru")
    expect(grupo).to_have_value("B")
    page.get_by_role("link",name="Remover Grupo: B").click()
    expect(linha.locator(".catalogo-vagas")).to_have_count(0)
    page.get_by_text("Qual grupo e reserva consultar?",exact=True).click()
    expect(page.get_by_text("outras redes públicas elegíveis",exact=False)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= largura
    assert all(not {"p1","p2","p3","red","acertos","valor_resultado"}.intersection(parse_qs(urlsplit(u).query))
               for u in roteiro)
    grupo.select_option("C")
    page.get_by_text("Mais filtros e ordenação",exact=True).click()
    page.locator('[name=ordem]').select_option("primeira")
    page.get_by_role("button",name="Buscar cursos").click()
    expect(page.locator("#resultado-ofertas .catalogo-legenda").first).to_contain_text("28/11/2026")
    page.get_by_role("link",name="Limpar todos os filtros").click()
    expect(grupo).to_have_value("")
    expect(termo).to_have_value("")
    expect(page.get_by_text("Página 1 de 93",exact=True)).to_be_visible()
    termo.fill("InovaSaúde")
    grupo.select_option("B")
    page.get_by_role("button",name="Buscar cursos").click()
    expect(page.locator("#resultado-ofertas .nome-oferta")).to_have_count(2)
    expect(page.locator("#oferta-9c22090c6a869f08 .catalogo-vagas dd")).to_have_text("2 vagas")
    expect(page.locator("#oferta-6f311c6eef99593f .catalogo-vagas dd")).to_have_text("2 vagas")
    termo.fill("Física Médica São Paulo")
    page.get_by_role("button", name="Buscar cursos").click()
    fisica = page.locator("#oferta-f145917b66498242")
    expect(fisica.locator(".catalogo-vagas dd")).to_have_text(["0 vagas", "0 vagas"])
    fisica.locator(".nome-oferta").click()
    expect(page.locator("#meu-grupo")).to_contain_text("Vagas iniciais do grupo B")
    expect(page.locator("#procura")).to_contain_text("213 escolhas / 4 vagas totais")
    page.get_by_role("link", name="Voltar aos cursos", exact=False).click()
    expect(grupo).to_have_value("B")
    if largura == 1280 and js:
        page.evaluate("document.documentElement.style.zoom=2")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.get_by_role("button",name="Buscar cursos")).to_be_visible()
    print(f"Catálogo: {largura} px, JS {js}, {len(r.body())} B e {altura} px de altura inicial.",flush=True)
    page.close()


if __name__ == "__main__":
    base = sys.argv[1].rstrip("/")
    saida = os.environ.get("CATALOGO_CAPTURAS")
    with sync_playwright() as pw:
        opts = {"executable_path":os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        b = pw.chromium.launch(**opts)
        for largura, js in ((320,False),(360,False),(390,True),(768,False),(1280,True)):
            percurso(b,base,largura,js,Path(saida) if saida else None)
        b.close()
