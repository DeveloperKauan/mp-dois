"""Cenário sintético → ficha → listas com grupo → ficha e cenário originais."""
import os
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


def percurso(browser, base, js):
    p = browser.new_page(viewport={"width": 360, "height": 800}, java_script_enabled=js)
    requisicoes = []
    p.on("request", lambda r: requisicoes.append(r.url))
    p.goto(base + "/planejar?coorte=regular_2027")
    p.locator("#p1").fill("55")
    p.locator("#p2").fill("56")
    p.get_by_role("button", name="Atualizar meu cenário").click()
    p.get_by_label("Curso, cidade ou instituição").fill("Medicina Bauru")
    p.get_by_role("button", name="Buscar cursos com este cenário").click()
    p.get_by_label("Grupo das vagas", exact=True).select_option("B")
    p.get_by_role("button", name="Buscar cursos", exact=True).click()
    codigo = "6a1ee0bdb1bc744f"
    p.locator("#oferta-" + codigo + " .nome-oferta").click()
    p.get_by_role("link", name="Comparar ofertas", exact=True).click()
    comparar = p.locator("#comparar-ofertas")
    comparar.get_by_label("Segunda oferta", exact=True).select_option("b5f089b5f840a5e8")
    comparar.get_by_label("Grupo das vagas na segunda oferta").select_option("")
    comparar.get_by_label("Reserva das vagas na segunda oferta").select_option("")
    comparar.get_by_role("button", name="Comparar ofertas", exact=True).click()
    p.get_by_role("button", name="Abrir listas desta oferta para o grupo B").click()
    expect(p.locator("#resultado-chamadas")).to_be_focused()
    expect(p.get_by_role("combobox", name="Grupo", exact=True)).to_have_value("B")
    expect(p.locator("#resultado-chamadas")).to_contain_text("USP 24010/0 · 1º semestre de 2026 · Grupo B")
    linhas = p.locator("#resultado-chamadas tbody tr")
    expect(linhas).to_have_count(1)
    expect(linhas.first.locator("td")).to_have_text(["1º", "1ª", "2"])
    # 4ª chamada sem grupo, presente apenas no geral.
    p.get_by_role("combobox", name="Grupo", exact=True).select_option("")
    p.get_by_role("button", name="Buscar nas listas").click()
    expect(linhas.last.locator("td")).to_have_text(["1º", "4ª", "1"])
    with p.expect_response(lambda r: "/ofertas/2026/" in r.url) as resposta:
        p.get_by_role("button", name="Voltar à ficha: Medicina", exact=False).click()
    assert resposta.value.request.method == "POST"
    assert "no-store" in resposta.value.headers["cache-control"]
    assert urlsplit(p.url).path == "/ofertas/2026/" + codigo
    expect(p.locator("#historico")).to_be_focused()
    expect(p.locator("#meu-grupo h2")).to_have_text("Vagas iniciais do grupo B")
    expect(p.locator("#comparar-ofertas [name=comparar_grupo]:is(select)")).to_have_value("")
    expect(p.locator("#comparar-ofertas [name=comparar_reserva]:is(select)")).to_have_value("")
    p.get_by_role("button", name="Voltar ao meu cenário").click()
    expect(p.locator("#p1")).to_have_value("55")
    expect(p.locator("#p2")).to_have_value("56")
    assert not any({"p1", "p2", "acertos", "red", "valor_resultado"} & parse_qs(urlsplit(u).query).keys()
                   for u in requisicoes)
    p.close()
    print("Medicina Bauru, grupo B: ida, filtro, retorno e cenário preservados; JS =", js, flush=True)


if __name__ == "__main__":
    with sync_playwright() as pw:
        opcoes = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        browser = pw.chromium.launch(**opcoes)
        for js in (False, True):
            percurso(browser, sys.argv[1].rstrip("/"), js)
        browser.close()
