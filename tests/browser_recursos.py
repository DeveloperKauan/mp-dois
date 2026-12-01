"""Verifica o acesso aos editais e links a partir de 320 px, sem saída para terceiros.

Rode o servidor Flask primeiro, então:
    python tests/browser_recursos.py http://127.0.0.1:8000
"""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def verificar(browser, base, largura):
    pagina = browser.new_page(
        viewport={"width": largura, "height": 800}, is_mobile=largura < 768, has_touch=largura < 768
    )
    pedidos = []
    pagina.on("request", lambda pedido: pedidos.append(pedido.url))
    resposta = pagina.goto(base + "/visualizador_pdf", wait_until="networkidle")
    assert resposta.ok
    assert pagina.evaluate("document.documentElement.scrollWidth") == largura
    assert pagina.get_by_role("heading", name="Prova de 2026: ingresso em 2027").is_visible()
    edital_atual = pagina.get_by_role("link", name="Edital de 2026 (PDF)", exact=True)
    assert urlsplit(edital_atual.get_attribute("href")).netloc == "stcdndev.blob.core.windows.net"
    assert pagina.get_by_role("link", name="retificação das vagas (PDF)").is_visible()
    pagina.get_by_text("Arquivo: prova de 2025, ingresso em 2026", exact=True).click()
    edital_anterior = pagina.get_by_role("link", name="edital de 2025 (PDF, 9,6 MB)", exact=True)
    assert edital_anterior.is_visible()
    assert "9,6 MB" in edital_anterior.inner_text()
    assert edital_anterior.get_attribute("href").startswith("/static/")
    assert not any(urlsplit(pedido).path.endswith(".pdf") for pedido in pedidos), pedidos
    assert pagina.locator("iframe").count() == 0

    pedidos.clear()
    resposta = pagina.goto(base + "/links", wait_until="networkidle")
    assert resposta.ok
    assert pagina.evaluate("document.documentElement.scrollWidth") == largura
    assert pagina.get_by_role("link", name="Fale com o Meu Provão no Instagram").is_visible()
    assert not any(urlsplit(pedido).path.lower().endswith((".png", ".webp", ".jpg")) and urlsplit(pedido).path not in ("/static/home-icone.png", "/static/home-logo.webp")
                   for pedido in pedidos), pedidos
    assert all(urlsplit(pedido).netloc == urlsplit(base).netloc for pedido in pedidos), pedidos
    pagina.close()


if __name__ == "__main__":
    base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    with sync_playwright() as pw:
        opcoes = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        navegador = pw.chromium.launch(**opcoes)
        for largura in (320, 360, 1280):
            verificar(navegador, base, largura)
        navegador.close()
    print("Links e edital: 320, 360 e 1.280 px; PDFs apenas sob ação; nenhum ícone social solicitado.")
