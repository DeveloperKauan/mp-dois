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
    card = page.locator("#gabarito")
    expect(card.get_by_text("O edital prevê a imagem da folha de respostas", exact=False)).to_be_hidden()
    card.get_by_text("Onde vejo o que marquei na prova?", exact=True).press("Enter")
    expect(card.get_by_text("O edital prevê a imagem da folha de respostas", exact=False)).to_be_visible()
    expect(card.get_by_text("o prazo começa quando sai o gabarito", exact=False)).to_be_visible()
    fonte = card.get_by_role("link", name="Ler a regra no edital (item 15.12)")
    assert urlsplit(fonte.get_attribute("href")).fragment == "page=24"
    page.get_by_role("link", name="Quero contestar uma questão").click()
    expect(page.locator("#recurso-gabarito")).to_be_focused()
    expect(page.locator("#recurso-gabarito .cal-data")).to_have_text("Após a publicação")
    bloco_recurso = page.locator("#recurso-gabarito")
    expect(bloco_recurso.get_by_text("Confira seu acesso antes do prazo.", exact=False)).to_be_visible()
    expect(bloco_recurso.get_by_role("link", name="Peça ajuda à secretaria da sua escola")).to_have_attribute(
        "href", "https://atendimento.educacao.sp.gov.br/knowledgebase/article/SED-06609/pt-br")
    expect(bloco_recurso.locator("input:not([type=checkbox])")).to_have_count(0)
    expect(bloco_recurso.get_by_text("quem esteve presente na prova recebe os pontos", exact=False)).to_be_hidden()
    recurso = page.locator("#recurso-gabarito").get_by_role("link", name="Abrir Área do Estudante na Vunesp")
    expect(recurso).to_be_visible()
    expect(recurso).to_have_attribute("href", "https://provaopaulistaseriado.vunesp.com.br/aluno")
    bloco_recurso.locator("summary").press("Enter")
    expect(bloco_recurso.get_by_text("Área do Estudante → Recurso", exact=True)).to_be_visible()
    expect(bloco_recurso.get_by_text("quem esteve presente na prova recebe os pontos", exact=False)).to_be_visible()
    for ancora, calendario, datas, link, destino in (
        ("resposta-gabarito", "Dezembro de 2026", ["2026-12-14"],
         "Consultar as decisões na Vunesp", "https://provaopaulistaseriado.vunesp.com.br/"),
        ("recurso-desempenho", "Janeiro de 2027", ["2027-01-07", "2027-01-08"],
         "Abrir Área do Estudante na Vunesp", "https://provaopaulistaseriado.vunesp.com.br/aluno"),
    ):
        page.goto(base + "/provao-2026#" + ancora)
        expect(page.get_by_role("table", name=calendario)).to_be_visible()
        evento = page.locator("#" + ancora)
        expect(evento).to_be_focused()
        expect(evento.get_by_role("link", name=link)).to_have_attribute("href", destino)
        assert evento.locator("time").evaluate_all("(els) => els.map(el => el.dateTime)") == datas
        if ancora == "resposta-gabarito":
            expect(evento).to_contain_text("Data prevista no edital")
        else:
            expect(evento).to_contain_text("redação do Seriado III")
    page.goto(base + "/provao-2026")
    page.get_by_role("link", name="9 de dezembro de 2026: Aplicação extra", exact=False).click()
    expect(page.locator("#aplicacao-extra")).to_be_focused()
    expect(page.locator("#aplicacao-extra dd").first).to_have_text("7h45")
    extra = page.locator("#aplicacao-extra")
    expect(extra.get_by_text("um dia útil a partir da data da prova", exact=True)).to_be_visible()
    expect(extra.get_by_role("link", name="Área do Estudante → Recurso")).to_have_attribute(
        "href", "https://provaopaulistaseriado.vunesp.com.br/aluno")
    comprovante = extra.get_by_text("comprovante de comparecimento", exact=False)
    expect(comprovante).to_be_hidden()
    extra.locator("summary").press("Enter")
    expect(comprovante).to_be_visible()
    expect(extra.get_by_role("link", name="Cronograma da Seduc (PDF)")).to_have_attribute(
        "href", "https://stcdndev.blob.core.windows.net/lib/SEED2602/Resoluo-Seduc-n-58-de-27-de-Maio-de-2026-d434a9b03d9c44f694635a8979286a2d.pdf#page=21")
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
    page.get_by_role("link", name="Acompanhar escolhas já feitas").click()
    assert urlsplit(page.url).path == "/nota-final"
    assert urlsplit(page.url).fragment == "titulo-opcoes"
    opcoes = page.get_by_role("heading", name="Minhas opções")
    expect(opcoes).to_be_focused()
    expect(opcoes).to_be_in_viewport()
    expect(page.locator(".ingresso-contagem")).to_contain_text("0 de 4")
    expect(page.locator(".plan-agora")).to_contain_text("Ingresso 2027 · 1º semestre")
    expect(page.get_by_role("searchbox", name="Buscar uma opção que você já escolheu")).to_be_visible()
    nota = page.locator('input[name="acompanhar_nota"]')
    expect(nota).to_be_hidden()
    expect(nota).to_have_value("")
    expect(page.locator(".ingresso-nota-confirmada")).to_have_count(0)
    page.get_by_role("link", name="Lista de espera: o que muda se eu me matricular?").click()
    espera = page.locator("#lista-de-chamada")
    expect(espera).to_be_focused()
    expect(espera).to_contain_text("uma das opções que você já escolheu")
    assert espera.locator("time").evaluate_all("(els) => els.map(el => el.dateTime)") == ["2027-02-10", "2027-02-14"]
    expect(espera.get_by_role("link", name="Abrir portal oficial do Provão")).to_have_attribute(
        "href", "https://provaopaulistaseriado.vunesp.com.br/")
    espera.locator("summary").press("Enter")
    expect(espera.get_by_text("Se efetivar a matrícula, você sai", exact=False)).to_be_visible()
    page.go_back()
    page.get_by_role("link", name="Pré-matrícula na USP por mais de uma seleção").click()
    assert urlsplit(page.url).path == "/provao-2026"
    assert urlsplit(page.url).fragment == "pre-matricula-usp-2027"
    faq = page.locator("#pre-matricula-usp-2027")
    expect(faq).to_be_focused()
    expect(faq).to_be_in_viewport()
    fonte = page.get_by_role("link", name="Ler a regra oficial da USP")
    # Algumas versões do Chromium abrem details ao navegar ao fragmento do summary.
    if fonte.is_visible():
        page.keyboard.press("Enter")
    expect(fonte).to_be_hidden()
    page.keyboard.press("Enter")
    expect(page.get_by_text("a vaga anterior é perdida no envio, sem volta")).to_be_visible()
    expect(page.get_by_text("Se a chamada do Provão for da lista de espera", exact=False)).to_be_visible()
    expect(fonte).to_have_attribute("href", "https://www.fuvest.br/wp-content/uploads/provao2027-resolucao.pdf#page=13")
    page.goto(base + "/nota-final")
    expect(page.locator('input[name="acompanhar_nota"]')).to_have_value("")
    atalho = page.get_by_role("link", name="Documentos e prazos de matrícula")
    atalho.press("Enter")
    expect(page.locator("#matricula-2027")).to_be_focused()
    matricula = page.get_by_role("region", name="Matrícula por instituição")
    expect(matricula.get_by_text("Não precisa esperar a nota:", exact=False)).to_be_visible()
    page.get_by_role("link", name="Vou para uma Fatec").press("Enter")
    fatec = page.get_by_role("region", name="Fatecs · do resultado à matrícula")
    expect(fatec.get_by_role("heading", level=3)).to_be_focused()
    expect(fatec.get_by_role("link", name="portal da Vunesp")).to_have_attribute("href", "https://provaopaulistaseriado.vunesp.com.br/")
    expect(fatec.get_by_role("link", name="Abrir Matrícula Remota no SIGA")).to_have_attribute(
        "href", "https://siga.cps.sp.gov.br/matricula/matricularemota.aspx")
    expect(fatec).to_contain_text("pode usar computador e internet na unidade")
    fatec.get_by_text("E se sobrarem vagas?").press("Enter")
    expect(fatec.get_by_text("Isso não é uma nova chamada do Provão.", exact=False)).to_be_visible()
    page.get_by_role("link", name="Vou para a USP").press("Enter")
    bloco = page.get_by_role("region", name="Passei na USP pelo Provão. Como faço a matrícula?")
    expect(bloco.get_by_role("heading", level=3)).to_be_focused()
    expect(bloco.get_by_role("link", name="Fazer a pré-matrícula no JúpiterWeb")).to_have_attribute(
        "href", "https://uspdigital.usp.br/jupiterweb/graduacaoMatriculaIngressante")
    expect(bloco.get_by_role("link", name="Efetivar a matrícula no JúpiterWeb")).to_have_attribute(
        "href", "https://uspdigital.usp.br/jupiterweb/graduacaoMatriculaIngressanteConfirm")
    expect(bloco).to_contain_text("26/02 às 8h a 03/03 às 12h")
    regra_doc = bloco.get_by_role("link", name="Ver a regra da USP (art. 30)")
    expect(regra_doc).to_be_hidden()
    bloco.get_by_text("Meus documentos da escola ainda não saíram. E agora?").press("Enter")
    expect(regra_doc).to_be_visible()
    expect(regra_doc).to_have_attribute("href", "https://www.fuvest.br/wp-content/uploads/provao2027-resolucao.pdf#page=10")
    expect(fatec.get_by_role("link", name="Ver a regra da USP (art. 30)")).to_have_count(0)
    espera = bloco.locator("#lista-espera-usp-2027")
    expect(espera.get_by_role("link", name="site da Fuvest")).to_be_hidden()
    espera.locator("summary").press("Enter")
    expect(espera.get_by_role("link", name="site da Fuvest")).to_have_attribute("href", "https://www.fuvest.br/")
    expect(espera).to_contain_text("30/03 às 8h a 01/04 às 12h")
    assert page.evaluate("document.documentElement.scrollWidth") <= largura

    page.goto(base + "/provao-2026")
    page.locator(".cal-documentos summary").click()
    expect(page.locator(".cal-documentos")).to_contain_text("encerrou em 27 de novembro de 2026")
    page.get_by_role("link", name="Como conferimos as vagas por grupo").click()
    assert urlsplit(page.url).fragment == "vagas-por-grupo"
    grupo = page.locator("#vagas-por-grupo")
    grupo.get_by_text("Regras, vagas e datas").click()
    expect(grupo).to_contain_text("925 de 925 ofertas")
    expect(grupo.get_by_role("link", name="Ver retificação das vagas (PDF)")).to_be_visible()
    dados = grupo.get_by_role("link", name="Conferir a cobertura do cruzamento (JSON)")
    expect(dados).to_have_attribute("href", "/static/pesquisa/p2/catalogo.json")
    page.goto(base + "/estudar/provas")
    treino = page.locator("#provas")
    expect(treino.get_by_role("heading", name="Treine com as provas de 2025")).to_be_visible()
    gabarito = page.locator("#gabarito-2026")
    expect(gabarito).to_contain_text("Gabaritos preliminares")
    gabarito.get_by_role("link", name="Resultado dos recursos").click()
    expect(page.locator("#resposta-gabarito")).to_be_focused()
    page.goto(base + "/estudar/provas")
    gabarito.get_by_text("Prazos e regras de cada aplicação").click()
    gabarito.get_by_role("link", name="Fiz a aplicação extra").click()
    expect(page.locator("#aplicacao-extra")).to_be_focused()
    expect(page.locator("#aplicacao-extra")).to_contain_text("Não use o calendário da prova regular")
    expect(page.locator("#aplicacao-extra").get_by_role("link", name="portal da Vunesp")).to_have_attribute(
        "href", "https://provaopaulistaseriado.vunesp.com.br/")
    page.goto(base + "/estudar/provas")
    gabarito.get_by_text("Prazos e regras de cada aplicação").click()
    gabarito.get_by_role("link", name="Gabarito e recurso da prova regular").click()
    assert urlsplit(page.url).fragment == "gabarito"
    expect(page.locator("#gabarito")).to_be_focused()
    expect(page.locator("#gabarito")).to_contain_text("ano, série, dia e versão do seu caderno")
    expect(page.get_by_role("link", name="Fui convocado para a aplicação extra")).to_have_attribute(
        "href", "#aplicacao-extra")
    page.get_by_role("link", name="Treinar com provas de 2025").click()
    assert urlsplit(page.url).fragment == "provas"
    expect(treino.get_by_role("heading", name="Treine com as provas de 2025")).to_be_visible()
    page.goto(base + "/visualizador_pdf#grupos")
    assert urlsplit(page.url).path == "/estudar/edital" and urlsplit(page.url).fragment == "grupos"
    expect(page.locator("#grupos")).to_be_visible()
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
