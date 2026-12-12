"""Percursos com toque, teclado e formulários HTML. Passe a URL local como argumento."""
import os
import sys
from playwright.sync_api import sync_playwright, expect


def testar(b, url, largura, js):
    toque = largura < 700
    p = b.new_page(viewport={"width": largura, "height": 800}, has_touch=toque,
                   is_mobile=toque, java_script_enabled=js, reduced_motion="reduce")
    p.set_default_timeout(6500)
    erros = []
    p.on("pageerror", lambda erro: erros.append(str(erro)))
    p.goto(url)
    p.fill("#curso-vagas", "Medicina Bauru")
    if js:
        sugestao = p.locator("#sugestoes [role=option]").first
        expect(sugestao).to_be_visible()
        if toque:
            sugestao.tap()
        else:
            p.keyboard.press("ArrowDown")
            p.keyboard.press("Enter")
        expect(p.locator("#titulo-curso")).to_contain_text("Medicina")
        p.click(".ficha-capa [data-salvar]")
        p.goto(url + "/cursos-e-vagas?q=Medicina")
        p.click('[data-salvar="b5f089b5f840a5e8"]')
        p.reload()
        p.click("[data-salvos]")
        caixas = p.locator(".mp-lista input")
        expect(caixas).to_have_count(2)
        caixas.first.check()
        expect(p.locator("[data-comparar]")).to_be_disabled()
        caixas.last.check()
        p.click("[data-comparar]")
        for numero in ("702", "828"):
            expect(p.locator(".b10-espelho").first).to_contain_text(numero)
        p.click("[data-salvos]")
        p.locator(".mp-lista article button").first.click()
        expect(caixas).to_have_count(1)
        p.keyboard.press("Escape")
        p.goto(url + "/estudar?mes=2026-03#roteiro-mensal")
        etapa = p.locator(".mp-check input").first
        etapa.check()
        p.reload()
        expect(etapa).to_be_checked()
        expect(p.locator(".mp-check small")).to_contain_text("1 de 3")
    else:
        p.keyboard.press("Enter")
        p.locator(".nome-oferta").first.click()
        expect(p.locator("#titulo-curso")).to_contain_text("Medicina")
    p.goto(url + "/planejar")
    p.click('.mp-anos [value="regular_2027"]')
    p.fill("#p1", "55")
    p.locator("#cenario button").filter(has_text="Atualizar meu cenário").first.click()
    expect(p.locator("#resultado")).to_be_visible()
    assert "55" not in p.url and "p1=" not in p.url
    p.goto(url + "/estudar?treino=1#treino")
    for i, valor in enumerate((1, 2, 0, 3)):
        p.check(f'.mp-treino [name=item{i}][value="{valor}"]')
    p.locator(".mp-treino button").click()
    expect(p.locator(".mp-balanco h2")).to_have_text("Você acertou 4 de 4")
    assert "item0" not in p.url and not erros, erros
    p.close()
    print(f"{largura}px JS={js} passou", flush=True)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura in (360, 1280):
            for js in (True, False):
                testar(browser, sys.argv[1].rstrip("/"), largura, js)
        browser.close()
