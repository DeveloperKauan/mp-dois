"""Exercita o percurso de um estudante contra Flask e agregados reais."""
import csv
import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright, expect


def verificar_tabela(pagina, limite):
    nome = re.compile("Distribuição de acertos:")
    expect(pagina.get_by_role("img", name=nome)).to_be_visible()
    expect(pagina.locator("#histograma-texto")).to_contain_text(f"De 0 a {limite} acertos")
    controle = pagina.locator("#tabela-distribuicao summary")
    controle.focus()
    pagina.keyboard.press("Space")
    tabela = pagina.locator("#tabela-distribuicao table")
    expect(tabela).to_be_visible()
    expect(tabela.locator("caption")).to_contain_text(f"0 a {limite} acertos")
    expect(tabela.locator("tbody tr")).to_have_count(limite + 1)
    if limite == 88:
        expect(tabela.locator("tbody tr").nth(30)).to_contain_text("9.275")
        expect(tabela.locator("tfoot")).to_contain_text("310.314")
    pagina.keyboard.press("Tab")
    regiao = pagina.get_by_role("region", name="Contagens por total de acertos")
    expect(regiao).to_be_focused()
    pagina.keyboard.press("End")
    expect(tabela.locator("tfoot")).to_be_in_viewport()
    assert regiao.evaluate("(el) => el.scrollTop > 0 && el.scrollWidth <= el.clientWidth")
    pagina.keyboard.press("Shift+Tab")
    expect(controle).to_be_focused()
    pagina.keyboard.press("Enter")
    expect(tabela).not_to_be_visible()


def ciclo_calculadora(pagina, url):
    pagina.goto(url + "/planejar?coorte=regular_2026")
    pagina.locator("#p1").fill("55")
    pagina.locator("#p2").fill("30")
    pagina.get_by_role("button", name="Atualizar meu cenário").click()
    pagina.get_by_text("Como ler os acertos e as referências", exact=True).click()
    pagina.get_by_role("button", name="Ver distribuição · Seriado II de 2025").click()
    expect(pagina.locator("#resultado-acertos")).to_be_focused()
    expect(pagina.get_by_label("Seus acertos")).to_have_value("")
    expect(pagina.locator("#limite-escala")).to_contain_text("88 itens")
    assert pagina.locator(".posicoes").count() == 0
    assert not urlsplit(pagina.url).query
    pagina.get_by_role("button", name="Voltar ao meu cenário").click()
    expect(pagina.locator("#p1")).to_have_value("55")
    expect(pagina.locator("#p2")).to_have_value("30")
    assert not urlsplit(pagina.url).query

def testar(browser, url, largura):
    p = browser.new_page(viewport={"width": largura, "height": 840}, is_mobile=largura < 768,
                         has_touch=largura < 768, java_script_enabled=False)
    def tela():
        p.wait_for_load_state("load")
        p.evaluate("document.fonts.ready")
        largura_atual = p.evaluate("document.documentElement.scrollWidth")
        assert largura_atual <= largura, (p.url, largura_atual, largura)

    def comparar():
        p.get_by_label("Ano da prova").select_option("2025")
        p.get_by_role("combobox", name="Série", exact=True).select_option("EM-3ª série")
        p.get_by_label("Seus acertos").fill("30")
        p.get_by_role("button", name="Comparar acertos").click()
        expect(p.get_by_text("47,45%")).to_be_visible()
        expect(p.locator("#resultado-acertos")).to_be_focused()
        assert urlsplit(p.url).fragment == "resultado-acertos"
        assert not urlsplit(p.url).query
        tela()

    p.goto(url)
    p.get_by_role("link", name="Comparar meus acertos", exact=True).click()
    assert urlsplit(p.url).path == "/analises"
    comparar()
    verificar_tabela(p, 88)
    tela()

    if largura in (320, 360, 1280):
        p.get_by_role("link", name="Fiz 30 acertos", exact=False).click()
        expect(p.get_by_role("heading", name="Fiz 30 acertos", exact=False)).to_be_visible()
        tela()
        pasta = os.environ.get("PROVAO_ARTEFATOS")
        if pasta:
            p.screenshot(path=str(Path(pasta) / f"materia-acertos-{largura}.png"), full_page=True)
        verificar_tabela(p, 88)
        with p.expect_download() as dado:
            p.get_by_role("link", name="Baixar distribuição de acertos").click()
        with dado.value.path().open(encoding="utf-8-sig") as f:
            n = sum(int(r["registros"]) for r in csv.DictReader(f, delimiter=";"))
        assert n == 310314
        p.get_by_role("link", name="Comparar meus acertos", exact=True).click()
        expect(p.locator("#comparar")).to_be_focused()
        expect(p.get_by_label("Seus acertos")).to_have_value("")
        comparar()

    p.get_by_role("button", name="Ver cursos e vagas", exact=True).click()
    p.get_by_label("Curso, cidade ou instituição").fill("Estatística São Carlos")
    p.get_by_role("button", name="Buscar cursos").click()
    assert urlsplit(p.url).fragment == "resultado-ofertas"
    assert "acertos" not in parse_qs(urlsplit(p.url).query)
    tela()
    p.get_by_role("button", name="Estatística e Ciência de Dados (Bacharelado)", exact=True).click()
    expect(p.locator("h1")).to_contain_text("Estatística e Ciência de Dados")
    expect(p.locator("#historico")).to_contain_text("55071/4")
    tela()
    p.get_by_role("button", name="Abrir listas desta oferta").click()
    expect(p.locator("#resultado-chamadas")).to_contain_text("55071/4")
    tela()
    p.get_by_role("link", name="Limpar seleção").click()
    p.get_by_label("Curso, instituição ou código").fill("oferta-que-nao-existe-999")
    p.get_by_role("button", name="Buscar nas listas").click()
    assert urlsplit(p.url).fragment == "resultado-chamadas"
    expect(p.get_by_text("Nenhuma convocação encontrada", exact=False)).to_be_visible()

    p.goto(url + "/analises?ano=2025&acertos=89")
    expect(p.get_by_role("alert")).to_contain_text("0 a 88")
    p.get_by_role("link", name="Corrigir dados da comparação").click()
    expect(p.get_by_label("Seus acertos")).to_be_focused()
    p.get_by_label("Seus acertos").fill("30")
    p.get_by_label("De onde vem o total?").select_option("simulado")
    p.get_by_role("button", name="Comparar acertos").click()
    expect(p.get_by_role("status")).to_contain_text("30 acertos de 90")
    assert p.locator(".posicoes").count() == 0
    tela()
    if largura in (320, 1280):
        ciclo_calculadora(p, url)
        tela()
    p.goto(url + "/calculadora")
    expect(p.get_by_role("heading", name="Entenda sua nota de 2026")).to_be_visible()
    p.get_by_role("link", name="Ver datas da edição 2026").click()
    expect(p.locator("#listas-vunesp").get_by_text("18 jan 2027", exact=True)).to_be_visible()
    tela()
    p.close()


if __name__ == "__main__":
    url = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    with sync_playwright() as pw:
        opcoes = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        browser = pw.chromium.launch(**opcoes)
        for largura in (320, 360, 390, 768, 1280):
            testar(browser, url, largura)
            print(f"Análises: percurso completo em {largura}px, sem JavaScript.", flush=True)
        browser.close()
