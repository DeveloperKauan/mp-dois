"""Exercita o percurso de um estudante contra Flask e agregados reais."""
import csv
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright, expect


def testar(browser, url, largura):
    p = browser.new_page(viewport={"width": largura, "height": 840}, is_mobile=largura < 768,
                         has_touch=largura < 768, java_script_enabled=False)
    def tela():
        largura_atual = p.evaluate("document.documentElement.scrollWidth")
        assert largura_atual <= largura, (p.url, largura_atual, largura)

    def comparar():
        p.get_by_label("Ano da prova").select_option("2025")
        p.get_by_role("combobox", name="Série", exact=True).select_option("EM-3ª série")
        p.get_by_label("Seus acertos").fill("30")
        p.get_by_role("button", name="Comparar acertos").click()
        expect(p.get_by_text("47,45%")).to_be_visible()
        assert urlsplit(p.url).fragment == "resultado-acertos"
        tela()

    p.goto(url)
    p.get_by_role("link", name="Comparar meus acertos", exact=True).click()
    assert urlsplit(p.url).path == "/analises"
    comparar()

    if largura == 360:
        p.get_by_role("link", name="Fiz 30 acertos", exact=False).click()
        expect(p.get_by_role("heading", name="Fiz 30 acertos", exact=False)).to_be_visible()
        tela()
        pasta = os.environ.get("PROVAO_ARTEFATOS")
        if pasta:
            p.screenshot(path=str(Path(pasta) / "materia-acertos-360.png"), full_page=True)
        with p.expect_download() as dado:
            p.get_by_role("link", name="Baixar distribuição de acertos").click()
        with dado.value.path().open(encoding="utf-8-sig") as f:
            n = sum(int(r["registros"]) for r in csv.DictReader(f, delimiter=";"))
        assert n == 310314
        p.goto(url + "/analises")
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
    p.get_by_role("link", name="Abrir listas desta oferta").click()
    expect(p.locator("#resultado-chamadas")).to_contain_text("55071/4")
    tela()
    p.get_by_role("link", name="Limpar seleção").click()
    p.get_by_label("Curso, instituição ou código").fill("oferta-que-nao-existe-999")
    p.get_by_role("button", name="Buscar nas listas").click()
    assert urlsplit(p.url).fragment == "resultado-chamadas"
    expect(p.get_by_text("Nenhuma convocação encontrada", exact=False)).to_be_visible()

    p.goto(url + "/analises?ano=2025&acertos=89")
    expect(p.get_by_role("alert")).to_contain_text("0 a 88")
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
