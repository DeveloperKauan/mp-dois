"""Do menu principal às ferramentas de estudo e à devolutiva, com e sem JS."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

MATERIAIS = ("provas", "redacao", "vestibulares", "edital", "leituras", "apoio")


def verificar(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 880}, is_mobile=largura < 768,
                         has_touch=largura < 768, java_script_enabled=js, reduced_motion="reduce")
    erros, rede = [], []
    p.on("pageerror", lambda e: erros.append(str(e)))
    p.on("request", lambda r: rede.append(r.url))
    p.goto(base)
    p.get_by_role("navigation", name="Ferramentas do estudante").get_by_role("link", name="Estudar").click()
    expect(p.get_by_role("heading", name="Estudar para o Provão", exact=True)).to_be_visible()
    p.locator("label[for=mesa-serie-2]").click()
    p.get_by_role("button", name="Abrir meu simulado").click()
    assert urlsplit(p.url).query == "serie=2"
    expect(p.get_by_role("link", name="Abrir caderno (PDF): 2ª série, 1º dia")).to_be_visible()
    for serie, limite in enumerate((90, 88, 88), 1):
        p.locator(f"label[for=prova-serie-{serie}]").click()
        campo = p.get_by_role("spinbutton", name="Acertos no simulado")
        expect(campo).to_have_attribute("max", str(limite))
        campo.fill(str(limite + 1))
        p.get_by_role("button", name="Comparar meus acertos").click()
        assert campo.evaluate("e => e.validity.rangeOverflow")
        campo.fill(str({1: 0, 2: 88, 3: 30}[serie]))
        with p.expect_response(lambda r: r.request.method == "POST") as resposta:
            p.get_by_role("button", name="Comparar meus acertos").click()
        assert resposta.value.headers["cache-control"] == "private, no-store"
        assert urlsplit(p.url).path == "/estudar/provas" and not urlsplit(p.url).query
        expect(p.locator("#comparacao-simulado")).to_be_visible()
    expect(p.locator("#comparacao-simulado")).to_contain_text("47,45%")
    expect(p.locator("#comparacao-simulado")).to_contain_text("310.314")
    p.get_by_role("spinbutton", name="Acertos no simulado").fill("")
    p.get_by_role("button", name="Comparar meus acertos").click()
    expect(p.locator("#comparacao-simulado")).to_contain_text("mediana foi de 30 acertos")
    p.get_by_role("button", name="Ver distribuição completa").click()
    assert urlsplit(p.url).path == "/analises"
    expect(p.get_by_role("combobox", name="Série", exact=True)).to_have_value("EM-3ª série")
    for slug in MATERIAIS:
        r = p.goto(base + "/estudar/" + slug)
        assert r.ok, slug
        expect(p.locator("main h1")).to_have_count(1)
        expect(p.get_by_role("navigation", name="Materiais de estudo").locator("[aria-current]")).to_be_visible()
        assert p.evaluate("document.documentElement.scrollWidth") == largura, (slug, largura)
        if largura >= 1280:
            miolo = p.locator(".mesa-material-conteudo").bounding_box()
            indice = p.locator(".mesa-material-indice").bounding_box()
            assert miolo["x"] + miolo["width"] < indice["x"], slug
    assert not [r for r in rede if urlsplit(r).netloc != urlsplit(base).netloc], rede
    assert not erros, erros
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura in (320, 390, 768, 1440):
            for js in (False, True):
                verificar(browser, sys.argv[1].rstrip("/"), largura, js)
                print(f"{largura}px JS={js}: Estudar, seis materiais e três séries OK", flush=True)
        browser.close()
