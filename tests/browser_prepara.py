"""Executar com python tests/browser_prepara.py http://localhost:5000 (Chromium).

Percorre o plano, a sessão, o caderno, o diagnóstico da turma e o uso sem internet."""
import os
import sys
from playwright.sync_api import sync_playwright, expect

url = sys.argv[1].rstrip('/') + '/prepara'


def plano(p, salvar=False, materia='0'):
    p.locator('.hero .primary').click()
    p.select_option('#priority', materia)
    if salvar:
        p.check('#remember')
    p.click('#plan button[type=submit], #plan button:not([type])')


def testar(context, largura):
    errors = []
    p = context.new_page()
    p.on('pageerror', lambda err: errors.append(str(err)))
    p.set_default_timeout(5000)
    p.goto(url)
    for m in (5, 30, 45, 15):
        p.click(f'[data-act="time:{m}"]')
        expect(p.locator('.badge')).to_have_text(f'{3*m} minutos')
        assert sum(int(t.split()[0]) for t in p.locator('.volta-trechos small').all_text_contents()) == m
    p.locator('#demoPlan .date:enabled').nth(1).click()
    expect(p.locator('#demoVolta .item')).to_contain_text('leitura de argumentos')
    plano(p)
    p.reload()
    expect(p.locator('.hero')).to_be_visible()
    plano(p, True)
    p.click('.acoes [data-act^="slot:"]')
    p.select_option('#duration', '5')
    p.click('#slot .primary')
    expect(p.locator('.hoje .capa-texto')).to_contain_text(', 5 minutos')
    expect(p.locator('.dias .line').first).to_contain_text('15 min')
    p.click('[data-act="begin"]')
    p.fill('#draft', 'Retomar 35% <sem HTML>')
    p.click('[data-act="pause"]')
    p.reload()
    p.click('[data-act="begin"]')
    expect(p.locator('#draft')).to_have_value('Retomar 35% <sem HTML>')
    for _ in range(2):
        p.click('[data-act="next"]')
    p.click('[data-act="answer:0"]')
    expect(p.locator('#feedback')).to_contain_text('A resposta é')
    p.click('[data-act="next"]')
    p.fill('#draft', 'Rever a parte que falta')
    p.click('[data-act="finish:2"]')
    expect(p.locator('.line').first).to_contain_text('Revisão')
    p.locator('.acoes [data-act="week"]').click()
    p.click('[data-act="ics"]')
    with p.expect_download() as info:
        p.click('[data-act="export"]')
    arquivo = info.value.path().read_text()
    assert 'BEGIN:VEVENT' in arquivo and 'Rever a parte' not in arquivo
    p.click('nav [data-act="progress"]:visible')
    p.click('.entry summary')
    expect(p.locator('.entry')).to_contain_text('Rever a parte que falta')
    p.click('header [data-act="settings"]')
    p.click('[data-act="reset"]')
    p.click('[data-act="erase"]')
    assert not p.evaluate("localStorage.getItem('prepara.ritmo.v1')")
    plano(p, materia='4')
    p.click('[data-act="begin"]')
    for _ in range(2):
        p.click('[data-act="next"]')
    expect(p.locator('#draft')).to_have_count(1)
    p.click('[data-act="pause"]')
    p.click('footer [data-act="school"]')
    with p.expect_download() as info:
        p.click('[data-act="guide"]')
    assert 'Quarta' in info.value.path().read_text()
    p.click('[data-act="treino"]')
    p.click('#treino .cta')
    for _ in range(4):
        p.locator('.alternativa').first.click()
        p.click('#treino .cta')
    expect(p.locator('#treino')).to_contain_text('Código da turma')
    p.fill('#codigos', 'BAAA BBAA')
    p.click('#gerar')
    expect(p.locator('#relatorio h3').first).to_have_text('Porcentagem: 2 de 2 erraram')
    p.evaluate("navigator.serviceWorker.ready.then(r => r.active.state)")
    context.set_offline(True)
    p.goto(url)
    p.reload()
    plano(p)
    p.click('[data-act="begin"]')
    for _ in range(2):
        p.click('[data-act="next"]')
    p.click('[data-act="answer:1"]')
    expect(p.locator('#feedback')).to_contain_text('Acertou')
    p.click('[data-act="home"]')
    p.click('header [data-act="settings"]')
    p.click('[data-act="reset"]')
    p.click('[data-act="erase"]')
    p.click('.hero .primary')
    p.select_option('#priority', '5')
    p.fill('#custom', 'Química <revisão>')
    p.check('#only')
    p.click('#plan .primary')
    p.click('.acoes [data-act^="skip:"]')
    expect(p.locator('.hoje h1')).to_have_text('Hoje é dia livre')
    p.click('[data-act="undo"]')
    expect(p.locator('.hoje h1')).to_have_text('Hoje é dia de Química <revisão>')
    p.click('[data-act="begin"]')
    p.click('[data-act="next"]')
    p.click('[data-act="next"]')
    p.fill('#draft', 'Minha tentativa no caderno')
    p.click('[data-act="next"]')
    p.click('[data-act="finish:1"]')
    expect(p.locator('#screen h1')).to_have_text('Sessão concluída!')
    assert not errors, errors
    print(largura, 'OK', flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
    for w in (390, 1440, 320, 430, 768, 1024):
        with b.new_context(viewport=dict(width=w, height=840), has_touch=w < 800,
                           reduced_motion='no-preference' if w == 390 else 'reduce') as context:
            testar(context, w)
