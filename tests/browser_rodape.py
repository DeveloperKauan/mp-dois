"""Percurso por teclado e capturas do rodapé. Use com um servidor Flask local."""
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, js):
    pagina = browser.new_page(viewport={"width": largura, "height": 850},
                              java_script_enabled=js, is_mobile=largura < 768,
                              has_touch=largura < 768, reduced_motion="reduce")
    codigo = "6a1ee0bdb1bc744f"
    pasta = os.environ.get("RODAPE_CAPTURAS")
    for rota in ("/", "/chamadas-anteriores", "/sobre", "/estudar/apoio",
                 "/cursos-e-vagas?q=zzzzzzzz", "/formulario", "/pagina-ausente"):
        pagina.goto(base + rota)
        rodape = pagina.get_by_role("contentinfo")
        expect(rodape).to_have_count(1)
        assert pagina.evaluate("document.documentElement.scrollWidth") == largura
        for link in rodape.get_by_role("link").all():
            assert link.bounding_box()["height"] >= 44
        if rota == "/estudar/apoio":
            assert not rodape.locator('a[href*="/estudar/apoio"]').count()
        if rota in ("/", "/chamadas-anteriores"):
            expect(rodape.locator(".mp-continuacao")).to_have_count(int(rota != "/"))
            if pasta:
                nome = "home" if rota == "/" else "chamadas"
                rodape.screenshot(path=Path(pasta) / f"{nome}-{largura}-js{int(js)}.png")
        if rota == "/chamadas-anteriores":
            rodape.locator(".mp-continuacao").focus()
            pagina.keyboard.press("Enter")
            expect(pagina.locator("#titulo-datas")).to_be_focused()
    pagina.goto(base + "/ofertas/2026/" + codigo)
    link = pagina.get_by_role("link", name="Comunicar um erro")
    link.focus()
    pagina.keyboard.press("Enter")
    pagina.wait_for_url("**/estudar/apoio?correcao=*#or-corrigir")
    destino = urlsplit(pagina.url)
    assert destino.query == "correcao=" + codigo and destino.fragment == "or-corrigir"
    expect(pagina.locator("#or-corrigir")).to_be_focused()
    pagina.keyboard.press("Tab")
    expect(pagina.locator("#modelo-correcao")).to_be_focused()
    pagina.keyboard.press("Tab")
    if js:
        expect(pagina.get_by_role("button", name="Copiar modelo")).to_be_focused()
        pagina.keyboard.press("Tab")
    expect(pagina.locator(".or-correcao a")).to_be_focused()
    pagina.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura in (320, 390, 1440, 1680):
            for js in (False, True):
                verificar(browser, sys.argv[1].rstrip("/"), largura, js)
                print(largura, "JS", js, "OK", flush=True)
        browser.close()
