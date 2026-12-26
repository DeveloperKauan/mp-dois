"""Teste local com gtag interceptado. Nenhum evento de teste vai ao Google."""
import logging
import os
from threading import Thread
from unittest.mock import patch
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright, expect

from app import app

logging.getLogger("werkzeug").setLevel(logging.ERROR)

def conferir(browser, base, largura):
    ctx = browser.new_context(viewport={"width":largura,"height":800}, reduced_motion="reduce")
    p = ctx.new_page()
    p.set_default_timeout(4000)
    google, erros = [], []
    p.on("pageerror",lambda e: erros.append(str(e)))
    def interceptar(r):
        if r.request.url.startswith("https://www.googletagmanager.com/gtag/js"):
            google.append(r.request.url)
            return r.fulfill(content_type="application/javascript",body='window.pronto = true;')
        if r.request.url.endswith("/eventos/uso"):
            return r.fulfill(status=204)
        if r.request.url.startswith(base+"/"):
            return r.continue_()
        r.abort()
    p.route("**/*",interceptar)
    p.goto(base+"/")
    assert not google
    p.locator('[data-ga="nao"]').click()
    p.goto(base+"/sobre")
    assert not google
    p.locator('[data-trocar-ga]').click()
    p.wait_for_function("document.querySelector('iframe[src=\"/medicao-google\"]')?.contentWindow.pronto")
    assert len(google)==1
    p.goto(base+"/cursos-e-vagas?q=medicina&nota=813#particular")
    p.wait_for_function("document.querySelector('iframe[src=\"/medicao-google\"]')?.contentWindow.pronto")
    dados = p.evaluate("""() => document.querySelector('iframe[src="/medicao-google"]').contentWindow.dataLayer.map(a=>Array.from(a))""")
    # A configuração do contêiner pode disparar uma vista antes do config do destino.
    globais = next(i for i,x in enumerate(dados) if x[0]=='set' and x[1].get('send_page_view') is False)
    assert globais < next(i for i,x in enumerate(dados) if x[0]=='js')
    assert dados[globais][1]['page_location'] == base + '/cursos-e-vagas'
    assert p.evaluate('''() => {
        const frame = document.querySelector('iframe[src="/medicao-google"]');
        const doc = frame.contentDocument.documentElement;
        return doc.clientHeight > 0 && doc.scrollHeight > doc.clientHeight &&
               frame.tabIndex === -1 && frame.getAttribute("aria-hidden") === "true";
    }''')
    assert len([x for x in dados if x[0]=='event' and x[1]=='page_view'])==1
    assert any(x[1]=='mp_busca_ok' for x in dados)
    assert all(s not in str(dados) for s in ['medicina','nota=813','#particular'])
    p.goto(base+'/sobre')
    p.locator('[data-trocar-ga]').click()
    expect(p.locator('iframe[src="/medicao-google"]')).to_have_count(0)
    n=len(google)
    p.goto(base+'/')
    assert len(google)==n
    ctx.clear_cookies()
    ctx.set_extra_http_headers({"DNT":"1"})
    p.goto(base+"/")
    assert not p.locator('[data-ga]').count()
    assert not erros, erros
    ctx.close()
    print("Analytics OK",largura)

if __name__ == "__main__":
    servidor = make_server("127.0.0.1", 0, app, threaded=True)
    base = "http://127.0.0.1:" + str(servidor.server_port)
    with patch.dict(app.config, USO_ATIVO=True, USO_ORIGEM=base, GA4_ID="G-TESTELOCAL"), sync_playwright() as pw:
        Thread(target=servidor.serve_forever,daemon=True).start()
        nav=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura in (390,1280):
            conferir(nav,base,largura)
        nav.close()
        servidor.shutdown()
