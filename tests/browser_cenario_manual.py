"""Sem edição conhecida: meta pessoal, oficina, oferta e limpeza em HTML."""
import os
import sys

from playwright.sync_api import sync_playwright


def percurso(browser, base, largura, javascript):
    page = browser.new_page(viewport={"width": largura, "height": 800}, java_script_enabled=javascript)
    page.goto(base + "/planejar")
    # Quem fez I em 2024 e II em 2025 e faz III em 2027 não deve usar
    # a sequência padrão de conclusão em 2027 (Edital 10/2026, 1.6.2).
    seletor = page.get_by_label("Qual é sua trajetória?")
    assert seletor.locator('option[value="regular_2027"]').text_content() == "Conclusão 2027 · 2025/2026/2027"
    assert seletor.get_attribute("aria-describedby") == "trajetoria-ajuda"
    assert page.evaluate("document.documentElement.scrollWidth") == largura
    seletor.select_option(label="Outros anos ou não sei")
    page.get_by_role("button", name="Aplicar trajetória").click()
    page.locator("#p1").fill("0")
    page.locator("#p2").fill("56")
    page.get_by_role("button", name="Atualizar meu cenário").click()
    assert page.locator(".plan-marcador strong").first.inner_text() == "0"
    assert page.locator("#p2").input_value() == "56"
    assert not page.locator(".plan-pares").count()
    assert "Plano sem edição definida" in page.locator(".plan-contexto").text_content()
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
    assert page.locator("#p2").input_value() == "56"
    page.get_by_role("button", name="Voltar à oferta selecionada").click()
    assert "/ofertas/2026/6a1ee0bdb1bc744f" in page.url
    assert page.locator("#titulo-recorte-cenario").is_visible()
    page.get_by_role("button", name="Voltar ao meu cenário").click()
    assert page.locator("#pratica_redacao").input_value() == "tese"
    assert "65" not in page.url
    page.get_by_role("link", name="Limpar cenário").click()
    assert page.locator("#p1").input_value() == ""
    assert not page.get_by_role("button", name="Retomar cenário salvo neste aparelho").count()
    page.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(**({"executable_path": os.environ["CHROMIUM_PATH"]} if os.getenv("CHROMIUM_PATH") else {}))
        for largura in (320, 390, 1280):
            for js in (False, True):
                percurso(browser, sys.argv[1].rstrip("/"), largura, js)
                print(f"Manual, {largura}px, JavaScript={js}: passou", flush=True)
        browser.close()
