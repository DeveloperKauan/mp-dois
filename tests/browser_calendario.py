"""Calendário mensal sem JS. Execute após abrir um Flask local."""
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def testar(browser, base, largura, js):
    page = browser.new_page(viewport={"width": largura, "height": 850},
                            java_script_enabled=js, is_mobile=largura < 768,
                            has_touch=largura < 768, reduced_motion="reduce")
    pedidos = []
    page.on("request", lambda r: pedidos.append(urlsplit(r.url)))
    assert page.goto(base + "/provao-2026", wait_until="networkidle").ok
    assert page.evaluate("document.documentElement.scrollWidth") <= largura
    dia = page.get_by_role("link", name="7 de dezembro de 2026: Gabarito; Recurso contra o gabarito", exact=True)
    dia.focus()
    page.keyboard.press("Enter")
    assert urlsplit(page.url).fragment == "gabarito"
    expect(page.locator("#gabarito")).to_be_focused()
    page.get_by_role("link", name="Quero contestar uma questão").click()
    expect(page.locator("#recurso-gabarito")).to_be_focused()
    expect(page.locator("#recurso-gabarito .cal-data")).to_have_text("Após a publicação")
    page.locator("#recurso-gabarito summary").click()
    expect(page.locator("#recurso-gabarito")).to_contain_text("Área do Estudante → Recurso")
    page.get_by_role("link", name="9 de dezembro de 2026: Aplicação extra", exact=False).click()
    expect(page.locator("#aplicacao-extra")).to_be_focused()
    expect(page.locator("#aplicacao-extra dd").first).to_have_text("7h45")
    page.locator("#aplicacao-extra summary").click()
    expect(page.get_by_text("Atende a convocados", exact=False)).to_be_visible()
    with page.expect_download() as d:
        page.get_by_role("link", name="Salvar os dois dias na minha agenda").click()
    assert d.value.suggested_filename == "provao-aplicacao-extra.ics"
    indice = page.get_by_role("navigation", name="Meses do calendário")
    indice.get_by_role("link", name="Jan/27").click()
    expect(page.get_by_role("table", name="Janeiro de 2027")).to_be_visible()
    if js:
        expect(page.locator("#mes-2026-12")).to_be_hidden()
        page.get_by_role("link", name="1ª chamada prevista", exact=False).first.click()
        expect(page.locator("#listas-vunesp")).to_be_focused()
        page.goto(base + "/provao-2026#aplicacao-extra")
        expect(page.locator("#aplicacao-extra")).to_be_in_viewport()
        expect(page.locator("#mes-2027-01")).to_be_hidden()
        indice.get_by_role("link", name="Jan/27").click()
        mes = page.locator("#mes-2027-01")
        mes.get_by_role("button", name="Ver mês inteiro").click()
        expect(mes.locator(".cal-eventos > li:visible")).to_have_count(mes.locator(".cal-eventos > li").count())
        mes.get_by_role("button", name="Ver um dia").click()
        assert mes.locator(".cal-eventos > li:visible").count() < mes.locator(".cal-eventos > li").count()
        page.get_by_role("link", name="1ª chamada prevista", exact=False).first.click()
    expect(page.locator("#listas-vunesp").get_by_text("18 jan 2027", exact=True)).to_be_visible()
    expect(page.locator("#meses-sem-dia")).to_contain_text("Junho de 2027")
    assert all(r.netloc == urlsplit(base).netloc and not r.path.endswith(".pdf") for r in pedidos)
    if pasta := os.environ.get("PROVAO_CALENDARIO_ARTEFATOS"):
        page.goto(base + "/provao-2026", wait_until="networkidle")
        page.screenshot(path=str(Path(pasta) / f"calendario-capa-{largura}.png"))
        page.locator("#mes-2026-12").screenshot(path=str(Path(pasta) / f"calendario-mes-{largura}.png"))
    page.close()


if __name__ == "__main__":
    base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    with sync_playwright() as pw:
        cfg = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        browser = pw.chromium.launch(**cfg)
        for largura in (320, 390, 1280):
            for js in (False, True):
                testar(browser, base, largura, js)
        browser.close()
    print("Calendário: 320/390/1.280 px, ação por teclado com e sem JS, sem download de PDF.")
