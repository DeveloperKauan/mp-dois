"""Roteiro do guia, diagnóstico e relatório. Executar com URL de laboratório."""
import os
import sys
from playwright.sync_api import sync_playwright, expect

base = sys.argv[1].rstrip('/')
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
    for width in (390, 1280, 320):
        p = b.new_page(viewport=dict(width=width, height=840), has_touch=width<800)
        p.set_default_timeout(5500)
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        for rota in ['/dados','/agenda','/biblioteca','/desempenho','/prepara','/']:
            assert p.goto(base+rota).status == 200
            p.evaluate('document.fonts.ready')
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), (width,rota)
        p.fill('#busca input','medicina bauru')
        p.press('#busca input','Enter')
        expect(p.locator('#total')).to_have_text('1 oferta')
        p.click('[data-ficha]')
        expect(p.locator('dialog')).to_contain_text('78,0')
        p.click('dialog [data-save]')
        p.click('.fechar')
        expect(p.locator('dialog')).to_be_hidden()
        expect(p.locator('#busca input')).to_have_value('medicina bauru')
        p.click('nav a[href^="/salvos"]')
        expect(p.locator('.comparar')).to_contain_text('Bauru')
        p.click('.comparar .cta')
        p.fill('[name=n]', '55')
        p.click('form button')
        expect(p.locator('#leitura')).to_contain_text('43 a 59')
        p.click('#leitura a')
        p.click('#treino .cta')
        for _ in range(4):
            p.locator('.alternativa').first.click()
            p.click('#treino .cta')
        expect(p.locator('#treino')).to_contain_text('1 de 4')
        p.click('#treino .cta')
        expect(p.locator('#treino')).to_contain_text('1 de 3')
        p.fill('#codigos','BAAA BBAA')
        p.click('#gerar')
        expect(p.locator('#relatorio h3').first).to_contain_text('Porcentagem · 2 de 2')
        p.goto(base+'/guias')
        p.fill('#localizador input','oficina redacao')
        p.press('#localizador input','Enter')
        p.wait_for_url('**/estudar/redacao')
        p.goto(base+'/desempenho?curso=6a1ee0bdb1bc744f')
        p.fill('[name=n]', '55')
        p.click('form button')
        p.click('#leitura button')
        expect(p.locator('#p1')).to_have_value('55')
        expect(p.locator('[name=oferta_preferida]').first).to_have_value('6a1ee0bdb1bc744f')
        assert not errors, errors
        print(width,'OK',flush=True)
        p.close()
    p = b.new_page(java_script_enabled=False)
    p.goto(base+'/')
    p.fill('#busca input','medicina bauru')
    p.click('#busca button')
    p.click('[data-ficha]')
    expect(p.locator('dialog')).to_contain_text('78,0')
    print('Sem JS OK')
