"""Coleta local em 360px; o banco é sintético e descartado ao sair."""
import os
from pathlib import Path
import sys
import tempfile
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.pop("SUPABASE_URL", None)
os.environ.pop("SUPABASE_ANON_KEY", None)
from app import app
from pesquisa.relatos_sqlite import RelatosSQLite
from test_formulario_relato import PerdeuResposta


def percurso(browser, base, js):
    page = browser.new_page(viewport={"width": 360, "height": 820}, is_mobile=True,
                            has_touch=True, java_script_enabled=js)
    page.goto(base + "/formulario?enviado=1")
    assert page.get_by_text("Relato enviado").count() == 0
    page.get_by_role("searchbox").fill("Medicina Bauru")
    page.locator(".procura-relato button").click()
    page.locator("#opcoes").get_by_role("link", name="Medicina (Bacharelado)").first.click()
    expect(page.locator(".rel-oferta").get_by_text("1º semestre de 2027")).to_be_visible()
    page.locator("#rel-grupo").select_option("A")
    page.get_by_label("Tipo de vaga no boletim").select_option("EP")
    nota = page.get_by_label("Nota final do boletim")
    expect(page.locator("[autofocus]")).to_have_count(0)
    nota.fill("101")
    page.get_by_role("checkbox").check()
    page.get_by_role("button", name="Enviar relato").click()
    page.wait_for_load_state("load")
    page.evaluate("document.fonts.ready")
    expect(nota).to_be_in_viewport()
    expect(nota).to_be_focused()
    expect(nota).to_have_attribute("aria-describedby", "erro-nota")
    expect(page.locator("[autofocus]")).to_have_count(1)
    expect(page.get_by_role("checkbox")).to_be_checked()
    nota.fill("72,340")
    page.get_by_role("button", name="Enviar relato").click()
    expect(page.get_by_role("heading", name="O envio ainda não foi confirmado")).to_be_visible()
    page.get_by_role("button", name="Confirmar o mesmo envio").click()
    expect(page.get_by_role("heading", name="Relato enviado")).to_be_visible()
    recibo = page.locator("#recibo").inner_text()
    assert page.url == base + "/formulario" and len(recibo) == 43
    expect(page.get_by_role("link", name="Falar com a equipe", exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") == 360
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        opt = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        browser = pw.chromium.launch(**opt)
        server = make_server("127.0.0.1", 0, app, threaded=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        app.config["PROVAO_RELATOS_SEGREDO"] = b"B" * 32
        try:
            for javascript in (False, True):
                arquivo = Path(tmp) / f"relatos-{javascript}.sqlite"
                arquivo.touch(mode=0o600)
                app.extensions["relatos_armazenamento_verificado"] = PerdeuResposta(RelatosSQLite(arquivo))
                percurso(browser, f"http://127.0.0.1:{server.server_port}", javascript)
                print(f"Formulário 360px, JS={javascript}: passou", flush=True)
        finally:
            server.shutdown()
            thread.join()
            browser.close()
