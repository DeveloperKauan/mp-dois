"""Percurso sem JS do guia à ficha e ao calendário; não toca em banco real."""
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura):
    pagina = browser.new_page(viewport={"width": largura, "height": 860},
                             java_script_enabled=False, is_mobile=largura < 768,
                             has_touch=largura < 768, reduced_motion="reduce")
    base_host = urlsplit(base).netloc
    rede = []
    pagina.on("request", lambda r: rede.append(urlsplit(r.url)))
    def conferir(destino=None):
        if destino:
            assert urlsplit(pagina.url).path == destino
        pagina.wait_for_load_state("load")
        pagina.evaluate("document.fonts.ready")
        medida = pagina.evaluate("document.documentElement.scrollWidth")
        assert medida == largura, (pagina.url, largura, medida)

    pagina.goto(base)
    pagina.get_by_role("navigation", name="Provas e gabaritos de 2025 por série").get_by_role("link", name="1ª série").click()
    conferir("/estudar/provas")
    if pasta := os.environ.get("PROVAO_JORNADA_ARTEFATOS"):
        pagina.screenshot(path=str(Path(pasta) / f"Guia-{largura}.png"), full_page=True)
    pagina.get_by_role("spinbutton", name="1º dia").fill("21")
    pagina.get_by_role("spinbutton", name="2º dia").fill("16")
    pagina.get_by_role("button", name="Calcular meu total").click()
    pagina.get_by_role("button", name="Ver distribuição completa").click()
    expect(pagina.get_by_label("Seus acertos")).to_have_value("37")
    assert "acertos" not in parse_qs(urlsplit(pagina.url).query)
    expect(pagina.get_by_role("combobox", name="Série", exact=True)).to_have_value("EM-1ª série")
    pagina.get_by_label("Ano da prova").select_option("2025")
    pagina.get_by_role("combobox", name="Série", exact=True).select_option("EM-3ª série")
    pagina.get_by_label("Seus acertos").fill("30")
    pagina.get_by_role("button", name="Comparar acertos").click()
    expect(pagina.get_by_text("Não calculamos sua posição:", exact=False)).to_be_visible()
    expect(pagina.get_by_text("47,45%")).to_have_count(0)
    pagina.get_by_label("De onde vem o total?").select_option("prova")
    pagina.get_by_role("button", name="Comparar acertos").click()
    expect(pagina.get_by_text("47,45%")).to_be_visible()
    pagina.get_by_role("button", name="Ver cursos e vagas", exact=True).click()
    conferir("/cursos-e-vagas")
    pagina.get_by_label("Curso, cidade ou instituição").fill("Estatística São Carlos")
    pagina.get_by_role("button", name="Buscar cursos").click()
    pagina.get_by_role("button", name="Estatística e Ciência de Dados (Bacharelado)", exact=True).click()
    conferir()
    assert "acertos" not in parse_qs(urlsplit(pagina.url).query)
    expect(pagina.locator("#notas [name=valor_resultado]")).to_have_value("30")
    expect(pagina.locator("#notas select")).to_have_value("acertos_2025")
    assert all("acertos=" not in r.query for r in rede)
    expect(pagina.locator("#notas")).to_contain_text("30 acertos")
    expect(pagina.locator("#notas")).to_contain_text("3ª série de 2025")
    expect(pagina.locator("#notas")).to_contain_text("Não temos nota de corte oficial verificada")
    expect(pagina.locator("#historico")).to_contain_text("4ª chamada")
    expect(pagina.locator("#vagas")).to_contain_text("1º semestre de 2027")
    expect(pagina.locator("#historico")).to_contain_text("1º semestre de 2026")
    if pasta:
        pagina.screenshot(path=str(Path(pasta) / f"Ficha-{largura}.png"), full_page=True)
    pagina.get_by_role("link", name="Ver datas e portal da Vunesp").click()
    conferir("/provao-2026")
    expect(pagina.locator("#resultado-vunesp").get_by_role("link", name="Consultar meu boletim")).to_have_attribute(
        "href", "https://provaopaulistaseriado.vunesp.com.br/aluno"
    )
    aliases = (
        ("/cartilhas#provas", "provas", "provas"),
        ("/vestibulares#panel-fuvest", "vestibulares", "panel-fuvest"),
        ("/visualizador_pdf#edicao-2025", "edital", "edicao-2025"),
        ("/redacoes?vestibular=provao&ano=2025#galeria", "redacao", "galeria"),
    )
    for antiga, secao, ancora in aliases:
        assert pagina.goto(base + antiga).ok, antiga
        conferir(f"/estudar/{secao}")
        destino = urlsplit(pagina.url)
        assert destino.fragment == ancora, pagina.url
        if ancora == "edicao-2025":
            expect(pagina.locator("#" + ancora)).to_have_count(1)
        else:
            expect(pagina.locator("#" + ancora)).to_be_visible()
    assert parse_qs(destino.query)["ano"] == ["2025"]
    assert parse_qs(destino.query)["vestibular"] == ["provao"]
    assert all(r.netloc == base_host for r in rede), rede
    pagina.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        cfg = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        navegador = pw.chromium.launch(**cfg)
        for largura in (320, 390, 1280):
            verificar(navegador, sys.argv[1].rstrip("/"), largura)
        navegador.close()
    print("Da prova à matrícula: contexto de acertos, ficha, lacuna de corte e calendário oficial, sem JS e sem banco.")
