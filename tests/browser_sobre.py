"""Entrada pelo rodapé e por /sobre#fontes; leitura, teclado e destinos sem JS."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 850},
                         is_mobile=largura < 768, has_touch=largura < 768,
                         java_script_enabled=js, reduced_motion="reduce")
    externos = []
    p.on("request", lambda r: externos.append(r.url) if urlsplit(r.url).netloc != urlsplit(base).netloc else None)
    assert p.goto(base + "/sobre#fontes").ok
    expect(p.locator("#titulo-fontes")).to_be_in_viewport()
    fichas = p.locator("#fontes details")
    expect(fichas).to_have_count(6)
    for ficha in fichas.all():
        controle = ficha.locator("summary")
        controle.focus()
        p.keyboard.press("Enter")
        expect(ficha.locator(".sb-ficha-corpo p").first).to_be_visible()
        expect(ficha.locator(".sb-origens a").first).to_be_visible()
        expect(ficha.locator(".sb-aplicar")).to_be_visible()
        assert p.evaluate("document.documentElement.scrollWidth") == largura
        p.keyboard.press("Enter")
    assert not externos, externos
    p.locator("summary").filter(has_text="Escolhas por vaga").click()
    p.get_by_role("link", name="Buscar minha oferta").click()
    assert urlsplit(p.url).path == "/cursos-e-vagas"
    p.locator("footer").get_by_role("link", name="Fontes dos dados").click()
    expect(p.locator("#titulo-fontes")).to_be_in_viewport()
    p.goto(base + "/sobre#colaborar")
    expect(p.locator("#sb-titulo-equipe")).to_be_in_viewport()
    p.get_by_role("link", name="Encontrei um erro no site").click()
    expect(p.locator("#or-projeto")).to_be_in_viewport()
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura in (320, 390, 768, 1440):
            for js in (False, True):
                verificar(browser, sys.argv[1].rstrip("/"), largura, js)
                print(f"{largura}px JS={js}: Sobre, seis fontes e retorno OK", flush=True)
        browser.close()
