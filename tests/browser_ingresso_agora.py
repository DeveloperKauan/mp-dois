"""Fluxos do ingresso atual e do planejamento de uma edição seguinte."""
import os
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 844},
                         is_mobile=largura < 768, has_touch=largura < 768,
                         java_script_enabled=js, reduced_motion="reduce")
    p.goto(base + "/nota-final")
    destaque = p.locator(".plan-agora")
    # O destaque pode mudar com o relógio; a prioridade de acesso ao portal não muda.
    expect(destaque.get_by_role("link", name="Abrir Área do Estudante na Vunesp")).to_be_in_viewport()
    expect(p.get_by_role("heading", name="Acompanhe seu ingresso")).to_be_visible()
    assert p.evaluate("document.documentElement.scrollWidth") == largura
    if p.get_by_role("link", name="Ver as próximas datas deste ingresso").count():
        p.get_by_role("link", name="Ver as próximas datas deste ingresso").click()
        expect(p.get_by_role("heading", name="Chamadas e datas · ingresso 2027")).to_be_in_viewport()

    p.locator("#boletim summary").click()
    p.get_by_role("textbox", name="Nota do boletim (0 a 100)").fill("75")
    p.get_by_label("Grupo, se souber").select_option("B")
    p.get_by_label("Buscar uma opção").fill("Medicina Bauru")
    p.get_by_role("button", name="Buscar opções").click()
    p.get_by_role("button", name="Adicionar Medicina (Bacharelado)", exact=False).click()
    with p.expect_response(lambda r: "/ofertas/2026/" in r.url) as historico:
        p.get_by_role("button", name="Ver histórico do ingresso 2026").click()
    assert historico.value.headers["cache-control"] == "private, no-store"
    assert "75" not in urlsplit(p.url).query
    expect(p.locator("#meu-grupo h2")).to_have_text("Vagas iniciais do grupo B")
    p.get_by_role("button", name="Voltar às minhas opções").click()
    expect(p.get_by_role("textbox", name="Nota do boletim (0 a 100)")).to_have_value("75")
    expect(p.locator(".plan-opcao h3", has_text="Medicina (Bacharelado)")).to_be_visible()

    oferta = base + "/ofertas/2026/6a1ee0bdb1bc744f?grupo_vagas=C"
    for controle in ("Acompanhar esta oferta", "Acompanhar"):
        p.goto(oferta)
        p.get_by_role("button", name=controle, exact=True).click()
        expect(p.get_by_label("Grupo, se souber")).to_have_value("C")
        expect(p.get_by_role("textbox", name="Nota do boletim (0 a 100)")).to_have_value("")
        p.get_by_role("button", name="Abrir ficha de Medicina", exact=False).click()
        expect(p.locator("#meu-grupo h2")).to_have_text("Vagas iniciais do grupo C")

    p.goto(base + "/planejar?coorte=regular_2027")
    p.locator("#p1").fill("55")
    p.locator("#p2").fill("56")
    if not js:
        p.get_by_role("button", name="Atualizar meu cenário").click()
    p.get_by_label("Curso, cidade ou instituição").fill("Medicina Bauru")
    p.get_by_role("button", name="Buscar cursos com este cenário").click()
    expect(p.get_by_text("Você está planejando o ingresso em", exact=False)).to_contain_text("2028")
    expect(p.locator(".curso-conferir")).to_have_count(0)
    with p.expect_response(lambda r: "/ofertas/2026/" in r.url) as resposta:
        p.get_by_role("button", name="Medicina (Bacharelado)", exact=True).click()
    assert resposta.value.headers["cache-control"] == "private, no-store"
    assert not {"p1", "p2", "p3"}.intersection(parse_qs(urlsplit(p.url).query))
    expect(p.get_by_role("heading", name="Referência para escolher onde estudar")).to_be_visible()
    expect(p.locator("#notas")).to_have_count(0)
    p.get_by_role("button", name="Voltar ao meu cenário").click()
    expect(p.locator("#p2")).to_have_value("56")
    assert p.evaluate("document.documentElement.scrollWidth") == largura
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        opt = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        navegador = pw.chromium.launch(**opt)
        for largura, js in ((320, False), (390, True), (1280, True)):
            verificar(navegador, sys.argv[1].rstrip("/"), largura, js)
            print(f"{largura}px / JS {js}: ingresso e recorte corretos.", flush=True)
        navegador.close()
