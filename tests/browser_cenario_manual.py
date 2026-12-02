"""Sem edição conhecida: meta pessoal, oficina, oferta e limpeza em HTML."""
import os
import sys

from playwright.sync_api import sync_playwright


def percurso(browser, base, javascript):
    page = browser.new_page(viewport={"width": 360, "height": 800}, java_script_enabled=javascript)
    page.goto(base + "/planejar")
    page.get_by_label("Qual é sua trajetória?").select_option("manual")
    page.get_by_role("button", name="Aplicar trajetória").click()
    page.locator("#p1").fill("0")
    page.get_by_role("button", name="Atualizar meu cenário").click()
    assert page.locator(".plan-marcador strong").first.inner_text() == "0"
    assert page.locator("#p2").input_value() == ""
    page.locator("#meta_pessoal_iii").fill("65")
    page.locator("#pratica_redacao").select_option("tese")
    page.get_by_role("button", name="Praticar redação na oficina").click()
    page.get_by_role("button", name="Voltar ao meu cenário").click()
    assert page.locator("#meta_pessoal_iii").input_value() == "65"
    page.get_by_label("Curso, cidade ou instituição").fill("Medicina Bauru")
    page.get_by_role("button", name="Buscar cursos com este cenário").click()
    page.get_by_role("button", name="Medicina (Bacharelado)", exact=True).click()
    assert page.locator("#titulo-recorte-cenario").is_visible()
    assert not page.locator("#notas").count()
    page.get_by_role("button", name="Voltar ao meu cenário").click()
    assert page.locator("#p1").input_value() == "0"
    assert page.locator("#pratica_redacao").input_value() == "tese"
    assert "65" not in page.url
    page.get_by_role("link", name="Limpar cenário").click()
    assert page.locator("#p1").input_value() == ""
    assert not page.get_by_role("button", name="Retomar cenário salvo neste aparelho").count()
    page.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(**({"executable_path": os.environ["CHROMIUM_PATH"]} if os.getenv("CHROMIUM_PATH") else {}))
        for js in (False, True):
            percurso(browser, sys.argv[1].rstrip("/"), js)
            print(f"Manual, 360px, JavaScript={js}: passou", flush=True)
        browser.close()
