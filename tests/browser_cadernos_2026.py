"""Caderno e gabarito por versão, sem baixar os PDFs durante o teste."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def conferir(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 850}, has_touch=largura < 768,
                         is_mobile=largura < 768, java_script_enabled=js, reduced_motion="reduce")
    externos = []

    def interceptar(rota):
        if urlsplit(rota.request.url).netloc == urlsplit(base).netloc:
            rota.continue_()
        else:
            externos.append((rota.request.url, rota.request.headers.get("referer")))
            rota.fulfill(status=204)

    p.route("**/*", interceptar)
    url = base + "/estudar/provas"
    assert p.goto(base + "/estudar").ok
    p.get_by_role("link", name="Conferir a prova de 2026 da 3ª série").click()
    assert p.url == url + "#gabarito-2026"
    painel = p.locator("#gabarito-2026")
    par = painel.locator(".par-oficial:visible")
    expect(painel).to_be_in_viewport()
    expect(par).to_have_count(0)
    for codigo in ("301", "351", "311", "361"):
        painel.locator(f'label[for="codigo-{codigo}"]').click()
        expect(par).to_have_count(0)
        for v in range(1, 5):
            if v == 2:
                p.keyboard.press("ArrowRight")
            else:
                painel.locator(f'label[for="versao-{codigo}-{v}"]').click()
            expect(par).to_have_count(1)
            expect(par).to_contain_text(f"{codigo} · versão {v}")
            for titulo, tipo in (("Caderno", "PROVA"), ("Gabarito", "GABARITO")):
                link = par.get_by_role("link", name=f"{titulo} {codigo}, versão {v}")
                assert f"SEED2602_{codigo}_3EM_CAD0{v}_{tipo}-" in link.get_attribute("href")
                assert link.bounding_box()["height"] >= 44
            assert p.evaluate("document.documentElement.scrollWidth") <= largura
    assert not externos, externos
    p.evaluate("document.documentElement.style.fontSize = '200%'")
    assert painel.evaluate("""el => [...el.querySelectorAll("label, fieldset, a")]
        .every(item => item.scrollWidth <= item.offsetWidth + 1)""")
    p.evaluate("document.documentElement.style.fontSize = ''")
    for link in par.get_by_role("link").all():
        href = link.get_attribute("href")
        with p.expect_request(href):
            link.click()
        assert externos[-1] == (href, None), externos
    assert p.url == url + "#gabarito-2026"
    assert len(externos) == 2

    # Quem chega de uma série continua no simulado; consultar 2026 não apaga respostas.
    p.goto(url + "?serie=2")
    expect(painel.locator(".escolha-prova")).to_be_hidden()
    dia = p.locator("#acertos-dia-2-1")
    dia.fill("15")
    painel.locator("summary").first.press("Enter")
    painel.locator('label[for="codigo-311"]').click()
    painel.locator('label[for="versao-311-1"]').click()
    expect(par.get_by_role("link", name="Gabarito 311, versão 1")).to_be_visible()
    expect(dia).to_have_value("15")
    expect(p.locator("#prova-serie-2")).to_be_checked()
    p.locator("#acertos-dia-2-2").fill("12")
    p.get_by_role("button", name="Calcular meu total").click()
    expect(p.locator("#comparacao-simulado")).to_contain_text("27/90")
    assert urlsplit(p.url).query == "serie=2"
    assert len(externos) == 2
    p.close()


if __name__ == "__main__":
    base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    with sync_playwright() as pw:
        cfg = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        browser = pw.chromium.launch(**cfg)
        for largura in (320, 360, 390, 768, 1280):
            for js in (False, True):
                conferir(browser, base, largura, js)
                print(f"Provas 2026: {largura}px JS={js}: OK", flush=True)
        browser.close()
