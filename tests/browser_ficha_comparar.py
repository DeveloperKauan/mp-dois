"""Ficha e comparação na mesma página. Administração e banco não participam deste percurso."""
import os
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

BAURU = "6a1ee0bdb1bc744f"
RP = "b5f089b5f840a5e8"


def checar(pagina, largura):
    assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth"), largura


def percurso(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 800}, has_touch=largura < 720,
                      java_script_enabled=js, reduced_motion="reduce")
    pedidos=[]
    p.on("request", lambda r: pedidos.append(r.url))
    p.goto(base+"/cursos-e-vagas?q=medicina+bauru&grupo_vagas=B&reserva_vagas=EP")
    p.locator("#oferta-"+BAURU+" .nome-oferta").click()
    expect(p.locator("#meu-grupo h2")).to_have_text("Vagas iniciais do grupo B")
    expect(p.locator("#meu-grupo dd").first).to_have_text("1 vaga")
    checar(p, largura)
    pasta = os.environ.get("FICHA_CAPTURAS")
    if pasta and largura in (360, 1280):
        p.screenshot(path=str(Path(pasta)/f"ficha-grupo-{largura}.png"))
    comp=p.locator("#comparar-ofertas")
    p.get_by_role("link",name="Comparar ofertas",exact=True).click()
    expect(comp).to_have_attribute("open","")
    comp.get_by_label("Segunda oferta",exact=True).select_option(RP)
    comp.get_by_label("Grupo das vagas na segunda oferta").select_option("A")
    comp.get_by_label("Reserva das vagas na segunda oferta").select_option("PPI")
    comp.get_by_role("button",name="Comparar ofertas",exact=True).click()
    tabela=comp.get_by_role("table",name="As duas ofertas, lado a lado")
    expect(tabela.locator("caption")).to_be_in_viewport()
    linhas=tabela.locator("tbody tr")
    expect(linhas.nth(0).locator("td").nth(0)).to_contain_text("EP: 1")
    expect(linhas.nth(0).locator("td").nth(1)).to_contain_text("PPI: 5")
    expect(linhas.nth(1).locator("td")).to_have_text(["Sem referência neste recorte"]*2)
    expect(linhas.nth(2).locator("td").nth(0)).to_contain_text("702 primeiras opções / 9 vagas")
    expect(linhas.nth(2).locator("td").nth(1)).to_contain_text("828 primeiras opções / 14 vagas")
    expect(linhas.last.locator("td").first).to_contain_text("4ª lista")
    expect(linhas.last.locator("td").last).to_contain_text("Sem histórico confirmado")
    if pasta and largura in (360,1280):
        tabela.locator("caption").scroll_into_view_if_needed()
        p.screenshot(path=str(Path(pasta)/f"comparacao-{largura}.png"))
    checar(p, largura)
    if largura==1280:
        p.evaluate("document.documentElement.style.zoom=2")
        checar(p, largura)
        p.evaluate("document.documentElement.style.zoom=1")
    # Conferir o próprio resultado não cancela a comparação nem o grupo.
    p.get_by_role("link",name="Conferir meu resultado").click()
    p.get_by_label("Meu resultado",exact=True).fill("22")
    p.get_by_role("button",name="Conferir meu resultado").click()
    expect(p.get_by_role("status")).to_contain_text("Você atingiu o mínimo de 22")
    expect(tabela).to_be_visible()
    # O POST posiciona a âncora do resultado após carregar a folha de estilos.
    p.wait_for_load_state("load")
    p.evaluate("document.fonts.ready")
    expect(p.locator("#meu-resultado")).to_be_in_viewport()
    comp.get_by_text("Trocar segunda oferta ou grupo",exact=True).click()
    comp.get_by_label("Buscar outra oferta").fill("zzz-nenhum-campus")
    comp.get_by_role("button",name="Buscar segunda oferta").click()
    expect(comp.get_by_text("Não encontramos outra oferta com esse nome",exact=False)).to_be_visible()
    expect(comp.locator(".b10-espelho")).to_be_visible()
    p.wait_for_load_state("load")
    p.evaluate("document.fonts.ready")
    remover = comp.get_by_role("button",name="Remover segunda oferta")
    expect(remover).to_be_in_viewport()
    if largura < 720:
        caixa = remover.bounding_box()
        assert caixa["y"] + caixa["height"] <= p.locator(".mp-barra").bounding_box()["y"]
    remover.click()
    expect(comp.locator(".b10-espelho")).to_have_count(0)
    expect(p.get_by_label("Meu resultado",exact=True)).to_have_value("22")
    p.locator(".ficha-voltar").get_by_text("Voltar aos cursos",exact=False).click()
    expect(p.get_by_label("Grupo das vagas",exact=True)).to_have_value("B")
    assert urlsplit(p.url).fragment == "oferta-"+BAURU
    expect(p.locator("#oferta-"+BAURU)).to_be_focused()
    # Página anterior real e exatamente o item, não o topo da consulta.
    p.goto(base+"/cursos-e-vagas?pagina=2&grupo_vagas=B")
    alvo=p.locator("#consulta-cursos li").nth(3)
    ancora=alvo.get_attribute("id")
    alvo.locator(".nome-oferta").click()
    p.locator(".ficha-voltar").get_by_text("Voltar aos cursos",exact=False).click()
    expect(p.get_by_text("Página 2 de 93",exact=True)).to_be_visible()
    expect(p.locator("#"+ancora)).to_be_focused()
    campos={"nota","p1","p2","p3","red","meta","meta_pessoal_iii","acertos","valor_resultado"}
    assert all(not campos.intersection(parse_qs(urlsplit(url).query)) for url in pedidos)
    print(f"Ficha: {largura}px, JS={js}, Bauru B/EP × Ribeirão A/PPI; resultado, procura, vazio, remoção e retorno à linha.",flush=True)
    p.close()


def cenario(browser, base):
    p=browser.new_page(viewport={"width":360,"height":800},java_script_enabled=False)
    p.goto(base+"/planejar?coorte=regular_2027")
    p.locator("#p1").fill("55")
    p.locator("#p2").fill("56")
    p.get_by_role("button",name="Atualizar meu cenário").click()
    p.get_by_label("Curso, cidade ou instituição").fill("Medicina Bauru")
    p.get_by_role("button",name="Buscar cursos com este cenário").click()
    p.get_by_label("Grupo das vagas",exact=True).select_option("C")
    p.get_by_role("button",name="Buscar cursos",exact=True).click()
    p.locator("#oferta-"+BAURU+" .nome-oferta").click()
    expect(p.locator("#titulo-recorte-cenario")).to_be_visible()
    c=p.locator("#comparar-ofertas")
    c.locator("summary").first.click()
    c.get_by_label("Segunda oferta",exact=True).select_option(RP)
    c.get_by_role("button",name="Comparar ofertas").click()
    expect(c.locator(".b10-espelho")).to_be_visible()
    p.get_by_role("button",name="Voltar ao meu cenário").click()
    expect(p.locator("#p1")).to_have_value("55")
    expect(p.locator("#p2")).to_have_value("56")
    p.get_by_role("button",name="Voltar à oferta selecionada").click()
    expect(p.locator("#meu-grupo h2")).to_have_text("Vagas iniciais do grupo C")
    expect(p.locator(".b10-espelho")).to_be_visible()
    p.get_by_role("button",name="Voltar aos cursos",exact=False).click()
    expect(p.get_by_label("Grupo das vagas",exact=True)).to_have_value("C")
    assert urlsplit(p.url).fragment == "oferta-"+BAURU
    p.goto(base+"/cursos-e-vagas?pagina=2&grupo_vagas=B")
    p.locator("#consulta-cursos li .nome-oferta").first.click()
    p.get_by_role("button",name="Simular mantendo esta oferta").click()
    p.get_by_label("Qual é sua trajetória?").select_option("regular_2027")
    p.get_by_role("button",name="Aplicar trajetória").click()
    p.locator("#p1").fill("55")
    p.get_by_role("button",name="Atualizar meu cenário").click()
    p.get_by_label("Curso, cidade ou instituição").fill("Engenharia")
    p.get_by_role("button",name="Buscar cursos com este cenário").click()
    expect(p.locator("nav.pags")).to_contain_text("Página 1 de ")
    expect(p.get_by_label("Grupo das vagas",exact=True)).to_have_value("B")
    p.close()
    print("55/56 → comparação → cenário → mesma oferta e linha com grupo C; sem JS.",flush=True)


if __name__=="__main__":
    base=sys.argv[1].rstrip("/")
    with sync_playwright() as pw:
        opt={"executable_path":os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        browser=pw.chromium.launch(**opt)
        for w, js in ((320,False),(360,False),(390,True),(768,False),(1280,True)):
            percurso(browser,base,w,js)
        cenario(browser,base)
        browser.close()
