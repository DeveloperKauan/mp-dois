"""B11 no navegador: familiar sem nota, edição certa e retorno privado da ficha."""
import os
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

BAURU = "6a1ee0bdb1bc744f"
PORTAL = "https://provaopaulistaseriado.vunesp.com.br/aluno"


def verificar(b, base, largura, js, pasta):
    p = b.new_page(viewport={"width":largura, "height":844}, java_script_enabled=js,
                   is_mobile=largura < 768, has_touch=largura < 768, reduced_motion="reduce")
    rede = []
    p.on("request", lambda r: rede.append(r))
    p.route("**/*", lambda r: r.continue_() if urlsplit(r.request.url).netloc == urlsplit(base).netloc else r.abort())

    def sem_overflow():
        assert p.evaluate("document.documentElement.scrollWidth") <= largura, p.url

    p.goto(base + "/nota-final")
    p.evaluate("document.fonts.ready")
    titulo = p.locator(".plan-agora")
    primeiro = titulo.get_by_role("link", name="Abrir Área do Estudante na Vunesp")
    expect(primeiro).to_have_attribute("href", PORTAL)
    expect(primeiro).to_be_in_viewport()
    assert primeiro.evaluate("e => e.getBoundingClientRect().height") >= 44
    expect(p.locator(".ingresso-contagem")).to_contain_text("0 de 4")
    nota = p.get_by_role("textbox", name="Nota do boletim (0 a 100)")
    expect(nota).to_be_hidden()
    assert p.locator("#opcao-"+BAURU).count() == 0
    if pasta and largura in (360,1280):
        p.screenshot(path=str(pasta / f"acompanhar-inicio-{largura}.png"))
    sem_overflow()
    if largura == 1280:
        acao, periodo = titulo.bounding_box(), p.locator(".ingresso-periodo").bounding_box()
        assert round(acao["y"]) == round(periodo["y"]) and periodo["x"] > acao["x"]+acao["width"]
    assert titulo.evaluate("e => parseFloat(getComputedStyle(e).paddingLeft)") >= 16

    busca = p.get_by_role("searchbox",name="Buscar uma opção que você já escolheu")
    busca.fill("curso inexistente 123")
    p.get_by_role("button",name="Buscar opções").click()
    expect(p.get_by_text("Nenhuma oferta encontrada.",exact=False)).to_be_visible()
    expect(p.locator("#resultados-opcoes")).to_be_focused()
    p.get_by_role("button",name="Limpar busca").click()
    expect(busca).to_have_value("")
    busca.fill("Medicina Bauru")
    busca.press("Enter")
    adicionar = p.locator(f'button[name=adicionar][value="{BAURU}"]')
    expect(adicionar).to_be_visible()  # Enter não depende de script para achar opções.
    adicionar.click()
    curso = p.locator("#opcao-"+BAURU)
    expect(curso.get_by_role("heading",name="Medicina (Bacharelado)")).to_be_visible()
    expect(p.locator(".ingresso-contagem")).to_contain_text("1 de 4")
    expect(p.locator(".ingresso-nota-confirmada")).to_have_count(0)
    expect(p.get_by_text("As opções dessa busca já estão na sua lista.")).to_be_visible()
    historico = curso.get_by_role("button",name="Ver histórico do ingresso 2026")
    with p.expect_response(lambda r: urlsplit(r.url).path.startswith("/ofertas/2026/")) as recebido:
        historico.click()
    assert recebido.value.request.method == "POST" and recebido.value.headers["cache-control"] == "private, no-store"
    expect(p.locator("#historico")).to_contain_text("2026")
    p.get_by_role("button",name="Voltar às minhas opções",exact=False).click()
    expect(curso).to_be_visible()
    expect(busca).to_have_value("Medicina Bauru")
    if pasta and largura in (360,1280):
        p.locator("#titulo-opcoes").scroll_into_view_if_needed()
        p.screenshot(path=str(pasta / f"acompanhar-opcao-{largura}.png"))

    controle = p.locator("#boletim summary")
    controle.focus()
    p.keyboard.press("Enter")
    expect(nota).to_be_visible()
    nota.fill("101")
    p.get_by_role("button",name="Atualizar acompanhamento").click()
    expect(p.get_by_role("alert")).to_contain_text("de 0 a 100")
    expect(nota).to_be_focused()
    expect(curso).to_be_visible()
    nota.fill("0")
    p.get_by_label("Grupo, se souber").select_option("B")
    # A busca também leva o rascunho da nota, sem uma etapa obrigatória de salvar.
    busca.fill("analise e desenvolvimento de sistemas")
    p.get_by_role("button",name="Buscar opções").click()
    expect(p.locator(".ingresso-nota-confirmada")).to_contain_text("Nota informada: 0")
    for count in (2,3,4):
        p.locator("button[name=adicionar]").first.click()
        expect(p.locator(".ingresso-contagem")).to_contain_text(f"{count} de 4")
    expect(p.get_by_text("Limite de quatro opções atingido.",exact=False)).to_be_visible()
    expect(p.locator("button[name=adicionar]")).to_have_count(0)
    expect(p.locator(".plan-opcao")).to_have_count(4)
    if pasta and largura == 1280:
        p.locator("#titulo-opcoes").scroll_into_view_if_needed()
        p.screenshot(path=str(pasta / "acompanhar-quatro-1280.png"))
    # Abrir direto, sem antes atualizar o que acabou de digitar.
    nota.fill("75,4")
    p.get_by_label("Grupo, se souber").select_option("C")
    curso.get_by_role("button",name="Abrir ficha de Medicina",exact=False).click()
    p.get_by_role("button",name="Voltar às minhas opções",exact=False).click()
    expect(p.locator(".plan-opcao")).to_have_count(4)
    expect(nota).to_have_value("75,4")
    expect(busca).to_have_value("analise e desenvolvimento de sistemas")
    expect(p.get_by_label("Grupo, se souber")).to_have_value("C")

    nota.fill("0")
    p.get_by_label("Grupo, se souber").select_option("B")
    p.get_by_label("Semestre de ingresso").select_option("2")
    p.get_by_role("button",name="Ver este período").click()
    expect(titulo).to_contain_text("Ingresso 2027 · 2º semestre")
    expect(p.locator(".plan-opcao")).to_have_count(0)
    expect(busca).to_have_count(0)
    expect(p.locator('time[datetime="2027-03"]')).to_be_visible()
    expect(p.get_by_text("Ainda sem dia definido.",exact=False).first).to_be_visible()
    expect(p.locator('time[datetime="2027-03-01"]')).to_have_count(0)
    expect(p.locator(".ingresso-nota-confirmada")).to_contain_text("Nota informada: 0")
    p.get_by_role("button",name="Voltar às opções de 2027/1").click()
    expect(p.locator(".plan-opcao")).to_have_count(4)
    expect(p.get_by_label("Grupo, se souber")).to_have_value("B")
    expect(busca).to_have_value("analise e desenvolvimento de sistemas")
    curso.get_by_role("button",name="Remover Medicina",exact=False).click()
    expect(curso).to_have_count(0)
    expect(p.locator(".ingresso-contagem")).to_contain_text("3 de 4")
    expect(p.get_by_role("status").filter(has_text="Opção removida")).to_be_visible()
    expect(p.locator("button[name=adicionar]").first).to_be_visible()
    p.get_by_role("button",name="Limpar nota").click()
    expect(nota).to_have_value("")
    expect(p.locator(".plan-opcao")).to_have_count(3)

    p.get_by_label("Ano de ingresso").select_option("2026")
    p.get_by_role("button",name="Ver este período").click()
    expect(titulo).to_contain_text("Ingresso 2026 · 1º semestre")
    expect(p.locator(".plan-opcao")).to_have_count(0)
    antigas = p.get_by_role("link",name="Ver chamadas anteriores do 1º semestre de 2026")
    expect(antigas).to_be_visible()
    antigas.click()
    expect(p.locator("#chamadas h1")).to_contain_text("Chamadas anteriores")
    assert "semestre=1" in urlsplit(p.url).query
    sem_overflow()
    privados = {"nota","q","oferta","grupo","reserva","acompanhar_nota","oferta_pausada","adicionar","remover"}
    assert all(privados.isdisjoint(parse_qs(urlsplit(r.url).query)) for r in rede)
    assert {urlsplit(r.url).netloc for r in rede} == {urlsplit(base).netloc}
    p.close()


if __name__ == "__main__":
    pasta = Path(os.environ["INGRESSO_CAPTURAS"]) if "INGRESSO_CAPTURAS" in os.environ else None
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura, js in ((320,False),(360,False),(390,True),(768,False),(1280,True)):
            verificar(b,sys.argv[1].rstrip("/"),largura,js,pasta)
            print(f"{largura}px JS={js}: sem nota, 1→4 opções, ida/volta, outro semestre, remoção e limpeza.",flush=True)
        b.close()
