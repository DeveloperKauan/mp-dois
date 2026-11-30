"""Calendário mensal sem JS. Execute após abrir um Flask local."""
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


def testar(browser, base, largura):
    page = browser.new_page(viewport={"width": largura, "height": 850},
                            java_script_enabled=False, is_mobile=largura < 768,
                            has_touch=largura < 768, reduced_motion="reduce")
    pedidos = []
    page.on("request", lambda r: pedidos.append(urlsplit(r.url)))
    assert page.goto(base + "/provao-2026", wait_until="networkidle").ok
    assert page.evaluate("document.documentElement.scrollWidth") <= largura
    dia = page.get_by_role("link", name="8 de dezembro de 2026: Recurso contra o gabarito", exact=True)
    dia.focus()
    page.keyboard.press("Enter")
    assert urlsplit(page.url).fragment == "recurso-gabarito"
    expect(page.locator("#recurso-gabarito")).to_be_focused()
    expect(page.get_by_role("table", name="Janeiro de 2027")).to_be_visible()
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
            testar(browser, base, largura)
        browser.close()
    print("Calendário: 320/390/1.280 px, ação por teclado e sem JS, sem download de PDF.")
