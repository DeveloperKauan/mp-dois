"""Uma oferta, dois tipos de resultado e uma resposta curta, mesmo sem JavaScript."""
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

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


if __name__ == "__main__":
    with sync_playwright() as pw:
        opts = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        b = pw.chromium.launch(**opts)
        for w, js in ((320, False),(390, False),(1280, True)):
            verificar(b, sys.argv[1].rstrip("/"), w, js)
        b.close()
    print("Curso → acertos/boletim → resposta, ⓘ no teclado e validação: 320/390/1280 px.")
