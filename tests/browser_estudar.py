"""Do menu principal às ferramentas de estudo e à devolutiva, com e sem JS."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

MATERIAIS = ("provas", "redacao", "vestibulares", "edital", "leituras", "apoio")


def verificar(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 880}, is_mobile=largura < 768,
                         has_touch=largura < 768, java_script_enabled=js, reduced_motion="reduce")
    erros, rede = [], []
    p.on("pageerror", lambda e: erros.append(str(e)))
    p.on("request", lambda r: rede.append(r.url))
    p.goto(base)
    navegacao = p.locator(".mp-barra" if largura <= 992 else ".mp-secoes")
    navegacao.get_by_role("link", name="Guias" if largura <= 992 else "Estudar").click()
    expect(p.get_by_role("heading", name="Estudar para o Provão", exact=True)).to_be_visible()
    duvidas = p.get_by_role("region", name="Tira-dúvidas")
    expect(duvidas.locator("summary")).to_have_count(4)
    expect(duvidas.get_by_text("Escolas estaduais da Seduc-SP.")).to_be_hidden()
    duvidas.get_by_text("Qual é o grupo da minha escola?").click()
    expect(duvidas.get_by_text("Escolas estaduais da Seduc-SP.")).to_be_visible()
    grupos = duvidas.get_by_role("link", name="Conferir meu grupo e as exceções")
    expect(grupos).to_have_attribute("href", "/estudar/edital#grupos")
    grupos.click()
    expect(p.locator("#grupos")).to_be_in_viewport()
    p.go_back()
    duvidas.get_by_text("Preciso me inscrever em cada prova?").click()
    expect(duvidas.get_by_text("Fazer a prova não inscreve você no Sisu nem no ENEM-USP.")).to_be_visible()
    expect(duvidas.get_by_text("Escolas estaduais da Seduc-SP.")).to_be_hidden()
    duvidas.get_by_text("Quem pode me ajudar?").click()
    expect(duvidas.get_by_role("link", name="Abrir a Área do Estudante")).to_have_attribute(
        "href", "https://provaopaulistaseriado.vunesp.com.br/aluno"
    )
    duvidas.get_by_text("Já escolhi o curso. E agora?").click()
    expect(duvidas.get_by_text("Ingresso 2027 · 1º semestre")).to_be_visible()
    duvidas.get_by_role("link", name="Ver chamadas e datas").click()
    assert urlsplit(p.url).fragment == "titulo-datas"
    expect(p.locator("#titulo-datas")).to_be_in_viewport()
    p.go_back()
    p.locator("label[for=mesa-serie-2]").click()
    p.get_by_role("link", name="Ver os dois dias e os gabaritos").click()
    assert urlsplit(p.url).query == "serie=2"
    expect(p.get_by_role("link", name="Abrir caderno (PDF): 2ª série, 1º dia")).to_be_visible()
    checklist = p.locator(".provas-check")
    checklist.locator("summary").click()
    for serie, pagina in ((1, 35), (2, 39), (3, 44)):
        link = checklist.get_by_role("link", name=f"Conteúdo programático de 2026: {serie}ª série (PDF)")
        expect(link).to_be_visible()
        assert urlsplit(link.get_attribute("href")).fragment == f"page={pagina}"
    expect(p.get_by_role("link", name="Página oficial da edição de 2025 na Vunesp")).to_have_attribute(
        "href", "https://www.vunesp.com.br/SEED2503"
    )
    checklist.locator("summary").click()
    aviso2 = p.locator(".prova-2 .simulado-dia").nth(1).get_by_text("questões 5 e 34", exact=False)
    aviso3 = p.locator(".prova-3 .simulado-dia").first.get_by_text("questões 42 e 47", exact=False)
    expect(aviso2).to_be_visible()
    expect(aviso3).to_be_hidden()
    expect(p.locator(".prova-1 .simulado-dia").get_by_text("Recursos de 2025:", exact=False)).to_have_count(0)
    p.locator("label[for=prova-serie-3]").click()
    expect(aviso3).to_be_visible()
    expect(aviso2).to_be_hidden()
    for serie in (2, 3):
        p.locator(f"label[for=prova-serie-{serie}]").click()
        expect(p.get_by_role("spinbutton")).to_have_count(2)
        painel = p.locator(f".prova-{serie} .simulado-devolutiva")
        painel.locator("summary").click()
        expect(painel).to_contain_text("88 itens")
        expect(painel).to_contain_text("mediana")
        painel.get_by_role("link").click()
        expect(p.get_by_label("Seus acertos")).to_have_value("")
        expect(p.get_by_role("combobox", name="Série", exact=True)).to_have_value(f"EM-{serie}ª série")
        expect(p.locator("#resultado-acertos .posicoes")).to_have_count(0)
        assert "acertos=" not in p.url
        p.go_back()
    p.locator("label[for=prova-serie-1]").click()
    for pontos in (0, 30, 90):
        p.wait_for_load_state("load")
        expect(p.get_by_role("spinbutton")).to_have_count(2)
        p.get_by_role("spinbutton", name="1º dia").fill(str(min(48, pontos)))
        p.get_by_role("spinbutton", name="2º dia").fill(str(max(0, pontos - 48)))
        with p.expect_response(lambda r: r.request.method == "POST") as resposta:
            p.get_by_role("button", name="Calcular meu total").click()
        assert resposta.value.headers["cache-control"] == "private, no-store"
        assert urlsplit(p.url).query == "serie=1"
        expect(p.locator("#comparacao-simulado .posicoes")).to_be_visible()
    for slug in MATERIAIS:
        r = p.goto(base + "/estudar/" + slug)
        assert r.ok, slug
        expect(p.locator("main h1")).to_have_count(1)
        nav = p.get_by_role("navigation", name="Materiais de estudo")
        expect(nav.get_by_role("heading", name="O que você quer fazer agora?")).to_be_visible()
        expect(nav.locator(".mesa-proximo a")).to_have_count(2)
        expect(nav.locator("[aria-current]")).to_be_hidden()
        nav.locator("summary").click()
        expect(nav.locator("[aria-current]")).to_be_visible()
        assert p.evaluate("document.documentElement.scrollWidth") == largura, (slug, largura)
        if largura >= 1280:
            miolo = p.locator(".mesa-material-conteudo").bounding_box()
            indice = p.locator(".mesa-material-indice").bounding_box()
            assert miolo["x"] + miolo["width"] < indice["x"], slug
    assert not [r for r in rede if urlsplit(r).netloc != urlsplit(base).netloc], rede
    # Nenhum caderno, gabarito ou edital deve baixar antes de o aluno abrir o link.
    pdfs = [r for r in rede if urlsplit(r).path.lower().endswith(".pdf")]
    assert not pdfs, pdfs
    assert not erros, erros
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura in (320, 390, 768, 1440):
            for js in (False, True):
                verificar(browser, sys.argv[1].rstrip("/"), largura, js)
                print(f"{largura}px JS={js}: Estudar, seis materiais e três séries OK", flush=True)
        browser.close()
