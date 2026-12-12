"""Caminhos da página inicial em Chromium, com e sem scripts."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, js):
    context = browser.new_context(viewport={"width": largura, "height": 850}, is_mobile=largura < 720,
                         has_touch=largura < 720, java_script_enabled=js, reduced_motion="reduce")
    p = context.new_page()
    erros = []
    p.on("pageerror", lambda e: erros.append(str(e)))
    p.goto(base + "/")
    expect(p.locator("[data-retomar]")).to_be_hidden()
    p.locator(".mp-menu summary").click()
    p.locator('.mp-menu a[href$="#mapa"]').click()
    expect(p.locator("#mapa")).to_be_visible()
    expect(p.locator("[data-termos]")).to_have_count(24)
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), largura
    if js:
        if largura < 720:
            for botao in p.locator(".lp-categorias button").all():
                botao.click()
                expect(botao).to_have_attribute("aria-pressed", "true")
                expect(p.locator("[data-termos]:visible")).to_have_count(8)
        busca = p.locator(".lp-filtrar input")
        busca.fill("xxyyzz")
        expect(p.locator(".lp-filtrar [role=status]")).to_contain_text("Nenhum")
        busca.press("Escape")
        expect(busca).to_have_value("")
        busca.fill("redacao")
        expect(p.locator("[data-termos]:visible")).to_have_count(1)
        busca.press("Enter")
        p.wait_for_url("**/estudar/redacao")
        p.goto(base + "/#mapa")
    else:
        expect(p.locator("[data-termos]:visible")).to_have_count(24)
    p.locator('.lp-painel a[href="#notas-aprovados"]').click()
    expect(p.locator("#titulo-notas")).to_be_in_viewport()
    expect(p.locator(".lp-distribuicao li")).to_have_count(4)
    campo = p.locator("#nota-local")
    if js:
        pedidos = []
        p.on("request", lambda r: pedidos.append(r.url))
        anterior = p.evaluate("JSON.stringify(localStorage)")
        for nota, total in [("0", "13"), ("60", "57"), ("79,99", "78"), ("80", "25"), ("100", "25")]:
            campo.fill(nota)
            expect(p.locator(".lp-destaque strong")).to_have_text(total)
        campo.fill("101")
        expect(campo).to_have_attribute("aria-invalid", "true")
        expect(p.locator(".lp-destaque")).to_have_count(0)
        assert anterior == p.evaluate("JSON.stringify(localStorage)")
        assert not pedidos, pedidos
    else:
        expect(campo).to_be_hidden()
    for serie in (2, 3, 1):
        p.locator(f'label[for="etapa-{serie}"]').click()
        expect(p.locator(".lp-rota:visible input[type=number]")).to_have_count(serie)
    p.fill(".rota-1 input[name=p1]", "55")
    p.locator(".rota-1 button").click()
    expect(p.locator(".plan-faixa")).to_contain_text("43 a 59 acertos")
    assert not urlsplit(p.url).query
    p.goto(base + "/")
    if js:
        retomar = p.locator("[data-retomar]")
        expect(retomar).to_be_visible()
        expect(retomar.locator("input")).to_have_count(0)
        retomar.locator("button").click()
        expect(p.locator("#p1")).to_have_value("55")
        p.goto(base + "/ofertas/2026/6a1ee0bdb1bc744f")
        p.locator("[data-salvar]").first.click()
        p.goto(base + "/")
        p.locator("[data-ver-salvos]").click()
        expect(p.locator(".mp-lista")).to_contain_text("Bauru")
        p.keyboard.press("Escape")
        expect(p.locator("[data-ver-salvos]")).to_be_focused()
        p.goto(base + "/estudar?mes=2026-05#roteiro-mensal")
        p.locator('#roteiro-mensal input[type=checkbox]').first.check()
        p.goto(base + "/")
        p.locator("[data-voltar-roteiro]").click()
        expect(p.locator('#roteiro-mes')).to_have_value("2026-05")
        expect(p.locator('#roteiro-mensal input[type=checkbox]').first).to_be_checked()
        p.goto(base + "/")
        outra = p.context.new_page()
        outra.goto(base + "/")
        outra.evaluate("localStorage.clear()")
        expect(retomar).to_be_hidden()
        expect(p.locator(".lp-continuar")).to_be_hidden()
        outra.close()
    else:
        expect(p.locator(".lp-continuar")).to_be_hidden()
    assert not erros, erros
    context.close()
    print(f"OK {largura} px JS={js}", flush=True)


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        for width in (390, 320, 1280):
            for ativo in (False, True):
                verificar(b, sys.argv[1].rstrip("/"), width, ativo)
        b.close()
