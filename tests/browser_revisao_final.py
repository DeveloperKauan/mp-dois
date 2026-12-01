"""Verifica as oito páginas principais e a galeria com respostas fora de ordem."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

CANONICAS = ("/", "/guia-do-provao", "/provao-2026", "/analises",
             "/cursos-e-vagas", "/analises/30-acertos-em-2025", "/calculadora", "/sobre")


def verificar_paginas(browser, base, largura):
    p = browser.new_page(viewport={"width": largura, "height": 830},
                         java_script_enabled=False, reduced_motion="reduce")
    for path in CANONICAS:
        assert p.goto(base + path, wait_until="load").ok, path
        p.evaluate("document.fonts.ready")
        assert p.evaluate("document.documentElement.scrollWidth") <= largura, (path, largura)
        expect(p.locator("main h1").first if p.locator("main h1").count() else p.locator("h1").first).to_be_visible()
    p.goto(base + "/guia-do-provao#galeria")
    expect(p.get_by_role("button", name="Buscar exemplos")).to_be_hidden()
    expect(p.get_by_text("A prática acima funciona sem JavaScript.", exact=False)).to_be_visible()
    p.goto(base + "/calculadora")
    assert p.get_by_role("link", name="Ler a seção 13 e o Anexo V do edital").get_attribute("href").endswith("#page=22")
    p.close()


def verificar_galeria(browser, base):
    p = browser.new_page(viewport={"width": 390, "height": 830})
    atrasadas = []

    def simulacao(rota):
        if "vestibular=provao" in rota.request.url:
            atrasadas.append(rota)
        else:
            rota.fulfill(json=[{"tema": "Resposta atual: Enem", "vestibular": "enem"}])

    p.route("**/redacao/listar?**", simulacao)
    p.goto(base + "/guia-do-provao#galeria", wait_until="domcontentloaded")
    campo = p.get_by_label("Escreva sua tese e seus dois argumentos")
    baixar = p.get_by_role("button", name="Baixar rascunho")
    expect(baixar).to_be_disabled()
    campo.fill("Tese de teste com acentuação.")
    with p.expect_download() as arquivo:
        baixar.click()
    assert arquivo.value.suggested_filename == "rascunho-redacao.txt"
    assert arquivo.value.path().read_text() == campo.input_value()
    filtro = p.get_by_role("combobox", name="Vestibular")
    filtro.select_option("provao")
    p.wait_for_timeout(150)
    assert atrasadas, "A consulta anterior precisa estar pendente"
    filtro.select_option("enem")
    expect(p.get_by_role("heading", name="Resposta atual: Enem")).to_be_visible()
    for rota in atrasadas:
        try:
            rota.fulfill(json=[{"tema": "Resposta antiga: Provão", "vestibular": "provao"}])
        except Exception:
            # Chromium pode encerrar a interceptação quando o cliente aborta.
            pass
    p.wait_for_timeout(150)  # Dá tempo para uma resposta tardia indevida aparecer.
    expect(p.locator("#redacoesList article")).to_have_count(1)
    expect(p.get_by_role("heading", name="Resposta antiga: Provão")).to_have_count(0)
    assert urlsplit(p.url).path == "/guia-do-provao"
    p.close()


if __name__ == "__main__":
    base = sys.argv[1].rstrip("/")
    with sync_playwright() as pw:
        opts = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        navegador = pw.chromium.launch(**opts)
        for largura in (320, 390, 768, 1280):
            verificar_paginas(navegador, base, largura)
        verificar_galeria(navegador, base)
        navegador.close()
    print("Oito páginas sem JS em quatro larguras; galeria descarta resposta desatualizada.")
