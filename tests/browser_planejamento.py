"""Percurso principal e nota final em Chromium, com servidor Flask local."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def verificar(browser, base, largura, javascript):
    page = browser.new_page(viewport={"width": largura, "height": 820},
                            is_mobile=largura < 768, has_touch=largura < 768,
                            java_script_enabled=javascript, reduced_motion="reduce")
    page.goto(base)
    hero = page.locator(".lp-hero")
    iniciar = hero.get_by_role("link", name="Abrir calculadora")
    boletim = hero.get_by_role("link", name="Já tenho minha nota final")
    assert page.evaluate("document.documentElement.scrollWidth") == largura
    assert iniciar.bounding_box()["y"] < 820
    assert boletim.bounding_box()["y"] < 820
    iniciar.click()
    page.get_by_label("Qual é sua trajetória?").select_option("historico_2025")
    page.get_by_role("button", name="Aplicar trajetória").click()
    page.locator("#p1").fill("55")
    page.locator("#p2").fill("56")
    page.get_by_label("Meta de estudo").fill("75")
    page.get_by_role("button", name="Atualizar meu cenário").click()
    assert page.locator(".plan-pares li").count() == 2
    assert "65 acertos" in page.locator(".plan-pares").inner_text()
    if javascript:
        page.goto(base + "/planejar?coorte=historico_2025")
        page.get_by_role("button", name="Retomar cenário salvo neste aparelho").click()
        assert page.locator("#p1").input_value() == "55"
        assert page.locator(".plan-pares li").count() == 2
    page.locator("#p2").fill("57")
    if not javascript:
        assert page.locator("#busca-cenario-sem-js").is_visible()
        page.locator("#p2").press("Enter")
    # Com JavaScript, a busca inclui a edição ainda não enviada.
    page.get_by_label("Curso, cidade ou instituição").fill("Medicina Bauru")
    page.get_by_role("button", name="Buscar cursos com este cenário").click()
    page.get_by_role("button", name="Medicina (Bacharelado)", exact=True).click()
    assert "24010/0" in page.locator("#historico").inner_text()
    assert "indisponível (N/A)" in page.locator("#referencia-oferta").inner_text()
    assert "55" not in urlsplit(page.url).query
    page.get_by_role("button", name="Voltar ao meu cenário").click()
    assert page.locator("#p1").input_value() == "55"
    assert page.locator("#p2").input_value() == "57"
    assert page.locator(".plan-pares li").count() == 2
    page.get_by_role("link", name="Estudar com a monitoria gratuita").click()
    assert urlsplit(page.url).fragment == "monitoria"
    convite = page.locator("#monitoria").get_by_role("link", name="Entrar no grupo do WhatsApp")
    assert convite.get_attribute("href").startswith("https://chat.whatsapp.com/")
    if javascript:
        page.goto(base + "/planejar?coorte=historico_2025")
        page.get_by_role("link", name="Limpar cenário").click()
        assert page.locator("#p1").input_value() == ""
        assert page.get_by_role("button", name="Retomar cenário salvo neste aparelho").count() == 0

    page.goto(base + "/nota-final")
    page.locator("#boletim summary").click()
    page.get_by_role("textbox", name="Nota do boletim (0 a 100)").fill("75")
    page.get_by_label("Buscar uma opção").fill("Medicina Bauru")
    page.get_by_role("button", name="Buscar opções").click()
    page.get_by_role("button", name="Adicionar Medicina (Bacharelado)", exact=False).click()
    assert "USP Bauru" in page.locator(".plan-opcao").inner_text()
    assert "75" not in urlsplit(page.url).query
    assert page.get_by_role("link", name="Abrir Área do Estudante na Vunesp").is_visible()
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        opt = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        navegador = pw.chromium.launch(**opt)
        for largura, js in ((360, False), (390, True), (1280, True)):
            verificar(navegador, sys.argv[1].rstrip("/"), largura, js)
            print(f"{largura}px · JS {'ativado' if js else 'desativado'} · percurso aprovado", flush=True)
        navegador.close()
