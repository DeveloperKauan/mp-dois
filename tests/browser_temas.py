"""B14: pesquisa pública e ida/volta do material, sem contato com Google nem PDFs."""
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, js):
    pagina=browser.new_page(viewport={"width":largura,"height":840}, is_mobile=largura<768,
                            has_touch=largura<768,java_script_enabled=js,reduced_motion="reduce")
    erros, externas, automativas = [], [], []
    destino = None
    def rede(rota):
        req = rota.request
        if urlsplit(req.url).netloc == urlsplit(base).netloc:
            return rota.continue_()
        if req.url == destino and req.is_navigation_request():
            externas.append(req.url)
            assert "referer" not in req.headers
            return rota.fulfill(status=200,content_type="text/html",body="<html lang='pt-BR'><title>Documento simulado</title></html>")
        automativas.append(req.url)
        return rota.abort()
    pagina.route("**/*", rede)
    pagina.on("pageerror", lambda erro: erros.append(str(erro)))
    pagina.goto(base)
    navegacao = pagina.locator(".mp-barra" if largura <= 992 else ".mp-secoes")
    navegacao.get_by_role("link", name="Guias" if largura <= 992 else "Estudar").click()
    pagina.get_by_role("link",name="Revisar por disciplina").click()
    expect(pagina.locator("#revisar")).to_be_in_viewport()
    secao = pagina.locator(".estante")
    secao.get_by_label("Disciplina",exact=True).select_option("matematica")
    secao.get_by_label("Série",exact=True).select_option("3")
    secao.get_by_label("Edição da prova").select_option("2025")
    secao.get_by_role("button",name="Ver temas da disciplina").click()
    res = secao.locator("#resultado-temas")
    expect(res).to_contain_text("3ª série de 2025")
    expect(res).to_contain_text("questão 1")
    expect(res).to_contain_text("área de figuras planas")
    assert pagina.evaluate("document.documentElement.scrollWidth") == largura
    if os.environ.get("CAPTURAS_PROTO") and largura in (360,1280):
        secao.locator("header").scroll_into_view_if_needed()
        pagina.evaluate("document.fonts.ready")
        pagina.screenshot(path=str(Path(os.environ["CAPTURAS_PROTO"])/f"estudar-{largura}.png"))
    acao = res.get_by_role("link",name="Abrir temas de Matemática no Google Docs")
    destino=acao.get_attribute("href")
    assert urlsplit(destino).hostname == "docs.google.com"
    assert not externas and not automativas
    acao.click()
    assert pagina.url == destino
    pagina.go_back()
    expect(secao.get_by_label("Disciplina",exact=True)).to_have_value("matematica")
    secao.get_by_label("Roteiro de 2026").select_option("2026-03")
    secao.get_by_role("button",name="Ver roteiro").click()
    expect(secao.locator("#resultado-temas")).to_contain_text("área de figuras planas")
    checklist = secao.get_by_role("link",name="Abrir checklist de março no Google Docs")
    destino=checklist.get_attribute("href")
    assert destino != externas[0]
    pagina.wait_for_load_state("load")
    checklist.click()
    assert pagina.url == destino
    pagina.go_back()
    expect(secao.get_by_label("Roteiro de 2026")).to_have_value("2026-03")

    secao.get_by_label("Disciplina",exact=True).select_option("filosofia")
    secao.get_by_label("Série",exact=True).select_option("2")
    secao.get_by_role("button",name="Ver temas da disciplina").click()
    expect(res).to_contain_text("Ainda não temos temas para este recorte")
    expect(res).not_to_contain_text("questão 1")
    res.get_by_role("link",name="Treinar com as provas de 2025 da 2ª série").click()
    expect(pagina.locator("#prova-serie-2")).to_be_checked()
    formulario = pagina.locator(".prova-2 .comparar-simulado")
    formulario.get_by_role("spinbutton",name="1º dia").fill("30")
    formulario.get_by_role("spinbutton",name="2º dia").fill("35")
    formulario.get_by_role("button",name="Calcular meu total").click()
    expect(pagina.locator("#comparacao-simulado")).to_contain_text("65/90")
    pagina.get_by_role("link",name="Voltar à minha revisão").click()
    expect(res).to_contain_text("Não há um guia com exemplos de Filosofia")
    params = parse_qs(urlsplit(pagina.url).query)
    assert params == {"disciplina":["filosofia"],"serie":["2"],"edicao":["2025"],"mes":["2026-03"]}
    # Trocar mês e edição juntos não deve reenviar um mês anterior oculto.
    secao.get_by_label("Roteiro de 2026").select_option("2026-05")
    secao.get_by_label("Edição da prova").select_option("2023")
    secao.get_by_role("button",name="Ver temas da disciplina").click()
    expect(res).to_contain_text("lógica")
    assert parse_qs(urlsplit(pagina.url).query)["mes"] == ["2026-05"]
    expect(secao.locator('[data-roteiro="2026-05"]')).to_be_visible()
    secao.get_by_role("link",name="Limpar filtros").click()
    expect(secao.get_by_label("Disciplina",exact=True)).to_have_value("")
    assert len(externas) == 2 and not automativas and not erros, (externas,automativas,erros)
    pagina.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura, js in [(320,False),(360,True),(390,False),(768,True),(1280,True)]:
            verificar(browser,sys.argv[1].rstrip("/"),largura,js)
            print(f"{largura}px JS={js}: temas, checklist e retorno do simulado; zero downloads automáticos",flush=True)
        browser.close()
