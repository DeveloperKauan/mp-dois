"""Treino após erro, consentimento local, recuperação, agenda e modo offline."""
import json
import os
import sys

from playwright.sync_api import expect, sync_playwright


def testar(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 820},
                         has_touch=largura < 600, is_mobile=largura < 600,
                         java_script_enabled=js, reduced_motion="reduce")
    erros = []
    p.on("pageerror", lambda e: erros.append(str(e)))
    p.goto(base + '/estudar?treino=1#treino')
    for i, valor in enumerate((1, 2, 3, 3)):
        p.check(f'.mp-treino [name=item{i}][value="{valor}"]')
    p.get_by_role("button", name="Corrigir meu treino").click()
    p.get_by_role("button", name="Praticar o que errei").click()
    expect(p.locator('.mp-exercicios fieldset')).to_have_count(1)
    expect(p.locator('.mp-exercicios')).to_contain_text('Velocidade média')
    assert '?' not in p.url
    p.evaluate('document.fonts.ready')
    assert p.evaluate("document.documentElement.scrollWidth") <= largura
    if js:
        assert not p.evaluate("localStorage.length")
        p.get_by_text('Guardar bloco neste aparelho').click()
        p.goto(base + '/estudar')
        p.get_by_text('Retomar minha revisão').click()
        expect(p.locator('.mp-exercicios')).to_contain_text('Velocidade média')
    p.check('.mp-exercicios [name=item0][value="3"]')
    p.get_by_text('Conferir respostas').click()
    expect(p.locator('.mp-balanco h2')).to_have_text('Você acertou 1 de 1')
    p.get_by_text('Avançar para o bloco 2').click()
    expect(p.locator('.mp-exercicios')).to_contain_text('18 km em 45 minutos')
    p.check('.mp-exercicios [name=item0][value="0"]')
    p.get_by_text('Conferir respostas').click()
    expect(p.locator('.mp-balanco h2')).to_have_text('Você acertou 1 de 1')
    if js:
        p.goto(base + '/provao-2026#gabarito')
        etapa = p.locator('#gabarito .cal-feito input')
        etapa.check()
        p.reload()
        expect(etapa).to_be_checked()
        p.goto(base + '/')
        p.evaluate("localStorage.setItem('outra-aplicacao','intacto')")
        p.get_by_text("Dados neste aparelho", exact=True).first.click()
        with p.expect_download() as download:
            p.get_by_text('Baixar meus dados').click()
        dados = json.loads(download.value.path().read_text())
        assert dados == {'mp.agenda.2026.v1': ['gabarito'],
                         'mp.revisao.v1': {'bloco': '1', 'temas': ['fisica']}}, dados
        p.get_by_text('Apagar dados locais').click()
        p.get_by_text('Confirmar exclusão local').click()
        p.wait_for_load_state()
        assert p.evaluate("Object.keys(localStorage)") == ['outra-aplicacao']
        p.route("**/api/catalogo", lambda r: r.fulfill(json={"itens": []}))
        p.fill("#curso-vagas", "sem resultado")
        expect(p.locator(".lp-busca-aviso")).to_contain_text("Nenhum resultado")
        p.context.set_offline(True)
        expect(p.locator('.mp-alerta-rede')).to_contain_text("Sem conexão")
        p.press("#curso-vagas", "Enter")
        expect(p.locator("#curso-vagas")).to_have_value("sem resultado")
        p.context.set_offline(False)
        expect(p.locator('.mp-alerta-rede')).to_contain_text("restabelecida")
    assert not erros, erros
    p.close()
    print(largura, js, 'OK', flush=True)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for w in (320, 390, 1280):
            for ativado in (False, True):
                testar(browser, sys.argv[1].rstrip('/'), w, ativado)
        browser.close()
