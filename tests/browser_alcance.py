"""Teste isolado em Chromium. Dados inventados em um banco temporário, sem chamadas externas."""
import logging
import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app import app

logging.getLogger("werkzeug").setLevel(logging.ERROR)


def conferir(browser, base, token, largura):
    ctx = browser.new_context(viewport={"width": largura, "height": 840}, reduced_motion="reduce")
    p = ctx.new_page()
    p.set_default_timeout(5000)
    p.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base + "/") else r.abort())
    erros, envios = [], []
    p.on("pageerror", lambda e: erros.append(str(e)))
    p.on("request", lambda r: envios.append(r) if r.url == base + "/eventos/uso" else None)

    def abrir(rota):
        p.goto(base + rota)
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), rota

    def conferir_acao(acao):
        p.wait_for_timeout(160)
        assert any(r.post_data_json[-1] == acao for r in envios), acao

    abrir("/?utm_source=instagram")
    conferir_acao("vista")
    assert envios[0].post_data_json == ["capa","instagram","pequena" if largura <= 760 else "grande","vista"]
    p.locator("main a[href='/provao-paulista']").first.click()
    expect(p.locator("h1")).to_have_text("Provão Paulista 2026")
    conferir_acao("clicou_provao")
    if os.environ.get("MP_CAPTURAS"):
        p.screenshot(path=os.environ["MP_CAPTURAS"] + "/guia" + str(largura) + ".png")
    abrir("/cursos-e-vagas?q=marcaSintetica0909")
    conferir_acao("busca_vazia")
    campo = p.locator("#procura input[name=q]")
    campo.fill("medicina")
    campo.press("Enter")
    conferir_acao("busca_ok")
    abrir("/calculadora/enem-sisu")
    p.locator("[data-exemplo]").click()
    expect(p.locator(".media-saida")).to_be_visible()
    assert not any(r.post_data_json[-1] in ("iniciou","resultado") for r in envios)
    p.locator('input[data-ano="2026"]').first.fill("716,3")
    p.locator('.media-form [type="submit"]').click()
    conferir_acao("resultado")
    abrir("/calculadora")
    segue = p.locator("[data-segue]")
    if not p.locator("#etapa-1").is_visible():
        segue.click()
    p.locator("#etapa-1 [data-parte=materias] input[data-max]").first.fill("9")
    segue.click()
    for serie in [2,3]:
        p.locator(f"[name=s{serie}_modo][value=pendente]").check()
        segue.click()
    segue.click()
    expect(p.locator('[data-calculadora]')).to_have_attribute("data-passo","resultado")
    p.wait_for_timeout(250)
    for pagina in ["calculadora","enem"]:
        for acao in ["iniciou","resultado"]:
            assert sum(r.post_data_json[0]==pagina and r.post_data_json[-1]==acao for r in envios)==1, (pagina,acao)
    abrir("/sobre")
    p.locator("[data-opcao-uso]").click()
    antes = len(envios)
    abrir("/agenda")
    assert len(envios) == antes
    for r in envios:
        assert "referer" not in r.headers and "cookie" not in r.headers
        assert all(v not in r.post_data for v in ("medicina","716","marcaSintetica","http","?","/"))
    abrir("/alcance")
    p.fill("#chave",token)
    p.click("#abrir")
    expect(p.locator("#numeros")).to_contain_text("Simulações concluídas")
    expect(p.locator("#chave")).to_have_value("")
    assert token not in p.content()
    p.locator("#tela").select_option("pequena")
    p.locator("#tela").select_option("")
    with p.expect_download() as download:
        p.click("#exportar")
    assert download.value.suggested_filename.endswith(".csv")
    p.locator("#atual").set_input_files({"name":"consultas.csv","mimeType":"text/csv",
        "buffer":'Consultas;Cliques;Impressões;Posição\nmeu provao;2;5;4\nprovão paulista;3;45;12\n<img onerror=alert(1)>;1;100;16'.encode()})
    p.click("#comparar")
    expect(p.locator("#grupos")).to_contain_text("Meu Provão · termo exato")
    expect(p.locator("#grupos")).to_contain_text("Provão Paulista · termo exato")
    assert p.locator("#consultas img").count()==0
    p.click("#exemplo")
    expect(p.locator("#exportar")).to_be_disabled()
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    if os.environ.get("MP_CAPTURAS"):
        p.screenshot(path=os.environ["MP_CAPTURAS"] + "/painel" + str(largura) + ".png", full_page=True)
    assert len(envios)==antes and not erros, erros
    ctx.close()
    print("Alcance OK",largura,flush=True)


if __name__ == "__main__":
    servidor = make_server("127.0.0.1", 0, app, threaded=True)
    base = "http://127.0.0.1:" + str(servidor.server_port)
    token = secrets.token_urlsafe(32)
    with TemporaryDirectory() as pasta, patch.dict(app.config, USO_ATIVO=True, USO_ORIGEM=base,
            USO_BANCO=str(Path(pasta)/"teste.sqlite3"), USO_TOKEN=token), sync_playwright() as pw:
        Thread(target=servidor.serve_forever,daemon=True).start()
        navegador = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura in (390,1280):
            conferir(navegador,base,token,largura)
        navegador.close()
        servidor.shutdown()
