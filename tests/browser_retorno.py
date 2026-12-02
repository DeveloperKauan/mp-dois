"""Uma oferta, dois tipos de resultado e uma resposta curta, mesmo sem JavaScript."""
import os
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, rede_js):
    p = browser.new_page(viewport={"width": largura, "height": 860},
                         java_script_enabled=rede_js, reduced_motion="reduce")
    p.goto(base + "/cursos-e-vagas")
    p.get_by_label("Curso, cidade ou instituição").fill("Estatística São Carlos")
    p.get_by_role("button", name="Buscar cursos").click()
    p.get_by_role("link", name="Estatística e Ciência de Dados (Bacharelado)", exact=True).click()
    expect(p.get_by_role("heading", name="E com meu resultado?")).to_be_visible()
    p.get_by_label("Meu resultado", exact=True).fill("22")
    with p.expect_response(lambda r: r.request.method == "POST") as recebido:
        p.get_by_role("button", name="Conferir meu resultado").click()
    assert recebido.value.headers["cache-control"] == "private, no-store"
    assert "valor_resultado" not in urlsplit(p.url).query
    expect(p.get_by_role("status")).to_contain_text("Você atingiu o mínimo")
    expect(p.locator(".retorno-indicadores > div")).to_have_count(5)
    expect(p.locator(".retorno-indicadores")).to_contain_text("Sem dados para prever")
    info = p.locator("#historico .mp-info summary")
    info.focus()
    p.keyboard.press("Enter")
    expect(p.get_by_text("Etecs do Centro Paula Souza.", exact=False)).to_be_visible()
    p.get_by_label("Qual resultado você tem?").select_option("boletim")
    p.get_by_label("Meu resultado", exact=True).fill("74,1")
    p.get_by_role("button", name="Conferir meu resultado").click()
    assert not {"valor_resultado", "nota", "acertos"}.intersection(parse_qs(urlsplit(p.url).query))
    expect(p.get_by_role("status")).to_contain_text("78 de 173")
    expect(p.get_by_role("status")).to_contain_text("Amostra geral de 2025, não do curso.")
    assert p.evaluate("document.documentElement.scrollWidth") == largura
    if pasta := os.environ.get("RETORNO_ARTEFATOS"):
        p.screenshot(path=str(Path(pasta) / f"Resultado-{largura}.png"))
    p.get_by_label("Meu resultado", exact=True).fill("1000")
    p.get_by_role("button", name="Conferir meu resultado").click()
    expect(p.get_by_role("alert")).to_contain_text("0 a 100")
    expect(p.locator(".retorno-indicadores")).to_have_count(0)
    p.close()


def verificar_ida_e_volta(browser, base, js):
    p = browser.new_page(viewport={"width": 320, "height": 720}, is_mobile=True,
                         has_touch=True, java_script_enabled=js)
    urls = []
    p.on("request", lambda req: urls.append(req.url))
    oferta = p.locator(".nome-oferta").first
    voltar = p.get_by_role("button", name="Voltar aos cursos", exact=False)

    p.goto(base + "/calculadora?modo=final")
    for campo, valor in (("p1", "66"), ("p2", "67"), ("p3", "68"), ("red", "15")):
        p.locator(f"[name={campo}]").fill(valor)
    p.get_by_role("button", name="Calcular estimativa de 2025").click()
    p.get_by_role("button", name="Ver cursos e vagas").click()
    oferta.click()
    faixa = p.get_by_text("Sua simulação: 70 a menos de 80", exact=False)
    expect(faixa).to_be_visible()
    with p.expect_response(lambda r: "/cursos-e-vagas" in r.url) as retorno:
        voltar.click()
    assert retorno.value.request.method == "POST"
    assert parse_qs(retorno.value.request.post_data)["faixa_simulada"] == ["70-80"]
    oferta.click()
    expect(faixa).to_be_visible()

    p.goto(base + "/analises")
    p.get_by_label("Seus acertos").fill("30")
    p.get_by_role("button", name="Comparar acertos").click()
    p.get_by_role("button", name="Ver cursos e vagas").click()
    p.get_by_label("Curso, cidade ou instituição").fill("Estatística São Carlos")
    p.get_by_role("button", name="Buscar cursos").click()
    oferta.click()
    expect(p.locator("#notas [name=valor_resultado]")).to_have_value("30")
    expect(p.locator("#notas select")).to_have_value("acertos_2025")
    p.get_by_role("link", name="Conferir meu resultado").click()
    p.locator("#notas [name=valor_resultado]").fill("31")
    caminho_ficha = urlsplit(p.url).path
    with p.expect_response(lambda r: r.request.method == "POST") as comparacao:
        p.get_by_role("button", name="Conferir meu resultado", exact=True).click()
    assert comparacao.value.headers["cache-control"] == "private, no-store"
    expect(p.get_by_text("31 acertos na 3ª série de 2025", exact=True)).to_be_visible()
    for rotulo in ("Escolhas por vaga · ingresso 2027", "Chamadas anteriores · ingresso 2026"):
        expect(p.locator(".retorno-indicadores").get_by_text(rotulo, exact=True)).to_be_visible()
    assert urlsplit(p.url).path == caminho_ficha
    with p.expect_response(lambda r: "/cursos-e-vagas" in r.url) as retorno:
        voltar.click()
    assert retorno.value.request.method == "POST"
    assert parse_qs(retorno.value.request.post_data)["acertos"] == ["30"]
    oferta.click()
    expect(p.locator("#notas [name=valor_resultado]")).to_have_value("30")
    expect(p.locator("#notas select")).to_have_value("acertos_2025")
    privados = {"faixa_simulada", "acertos", "valor_resultado", "p1", "p2", "p3", "red", "nota"}
    assert all(privados.isdisjoint(parse_qs(urlsplit(url).query)) for url in urls)
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        opts = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        b = pw.chromium.launch(**opts)
        for w, js in ((320, False),(390, False),(1280, True)):
            verificar(b, sys.argv[1].rstrip("/"), w, js)
        for js in (False, True):
            verificar_ida_e_volta(b, sys.argv[1].rstrip("/"), js)
        b.close()
    print("Curso → acertos/boletim → resposta, ⓘ no teclado e validação: 320/390/1280 px.")
