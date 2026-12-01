"""Home até o material, volta ao índice e limite da comparação (sem consultar terceiros)."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 800}, is_mobile=True,
                         has_touch=True, java_script_enabled=js, reduced_motion="reduce")
    p.goto(base)
    p.get_by_role("link", name="Abrir provas da minha série").click()
    menu = p.get_by_role("navigation", name="Escolha o que estudar")
    for nome in ("Redação", "Vestibulares", "Leituras", "Editais", "Apoio", "Provas por série"):
        menu.get_by_role("link", name=nome, exact=True).click()
        expect(menu.get_by_role("link", name=nome, exact=True)).to_have_attribute("aria-current", "page")
        p.get_by_role("link", name="Escolher outro material").click()
        expect(menu).to_be_in_viewport()
        expect(menu).to_be_focused()
        assert p.evaluate("document.documentElement.scrollWidth") == largura
    for serie, limite in enumerate((90, 88, 88), 1):
        p.locator(f"label[for=prova-serie-{serie}]").click()
        campo = p.get_by_role("spinbutton", name="Acertos no simulado")
        expect(campo).to_have_attribute("max", str(limite))
        campo.fill(str(limite + 1))
        p.get_by_role("button", name="Comparar meus acertos").click()
        assert urlsplit(p.url).path == "/guia-do-provao"
        assert campo.evaluate("e => e.validity.rangeOverflow")
        campo.fill(str(limite))
        p.get_by_role("button", name="Comparar meus acertos").click()
        assert urlsplit(p.url).path == "/analises" and "acertos" not in p.url
        expect(p.get_by_label("Seus acertos")).to_have_value(str(limite))
        expect(p.get_by_role("combobox", name="Série", exact=True)).to_have_value(f"EM-{serie}ª série")
        p.go_back()
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura in (320, 390):
            for js in (False, True):
                verificar(browser, sys.argv[1].rstrip("/"), largura, js)
                print(f"{largura}px JS={js}: seis materiais e três séries OK", flush=True)
        browser.close()
