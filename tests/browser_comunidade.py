"""B15/B16. Destinos conferidos sem entrar em grupo, encaminhar mensagem ou enviar formulário."""
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, js):
    p=browser.new_page(viewport={"width":largura,"height":800},is_mobile=largura<768,
                       has_touch=largura<768,java_script_enabled=js,reduced_motion="reduce")
    err, externas=[],[]
    p.on("pageerror",lambda e:err.append(str(e)))
    def rede(route):
        if urlsplit(route.request.url).netloc==urlsplit(base).netloc:
            return route.continue_()
        externas.append(route.request.url)
        return route.abort()
    p.route("**/*",rede)
    p.goto(base)
    cta=p.locator(".lp-hero").get_by_role("link",name="Abrir calculadora")
    expect(cta).to_be_in_viewport()
    expect(cta).to_have_attribute("href","/planejar")
    expect(p.locator(".lp-hero").get_by_role("link",name="Já tenho minha nota final")).to_have_attribute("href","/nota-final")
    if js:
        p.locator(".mp-menu summary").focus()
        p.keyboard.press("Enter")
        expect(p.locator(".mp-menu a").last).to_be_visible()
        p.keyboard.press("Escape")
        expect(p.locator(".mp-menu summary")).to_be_focused()
    p.locator(".mp-menu summary").click()
    p.locator(".mp-menu").get_by_role("link",name="Monitorias",exact=True).click()
    monitoria=p.locator("section#monitoria")
    expect(monitoria).to_be_focused()
    expect(monitoria.get_by_role("link",name="Entrar no grupo do WhatsApp")).to_have_attribute(
        "href","https://chat.whatsapp.com/DKwd9hgYNHGKSSyKP9tJhS")
    expect(monitoria).to_contain_text("não está disponível sem login")
    expect(monitoria.get_by_role("link",name="tente o Discord")).to_have_attribute("href","https://discord.gg/NFmkM5kNPX")
    assert not monitoria.get_by_role('link',name='Abrir formulário').count()
    if os.environ.get("CAPTURAS_PROTO") and largura in (360,1280):
        p.evaluate("document.fonts.ready")
        p.screenshot(path=str(Path(os.environ['CAPTURAS_PROTO'])/f"monitoria-{largura}.png"))
    p.get_by_role("contentinfo").get_by_role("link",name="Comunidade").click()
    area=p.locator("section#comunidade")
    expect(area).to_be_focused()
    area.locator("summary",has_text="Minha família").focus()
    p.keyboard.press("Enter")
    expect(area.get_by_role("link",name="Abrir Área do Estudante da Vunesp")).to_have_attribute("href","https://provaopaulistaseriado.vunesp.com.br/aluno")
    if os.environ.get("CAPTURAS_PROTO") and largura in (360,1280):
        p.screenshot(path=str(Path(os.environ['CAPTURAS_PROTO'])/f"comunidade-{largura}.png"))
    area.get_by_role("link",name="Acompanhar as opções e as datas sem informar nota").click()
    expect(p.get_by_role("heading",name="Acompanhe seu ingresso")).to_be_visible()
    p.get_by_role("contentinfo").get_by_role("link",name="Comunidade").click()
    area.locator("summary",has_text="Já passei").click()
    expect(area.get_by_role("link",name="Fale com a equipe no Instagram")).to_have_attribute("href","https://www.instagram.com/meuprovao/")
    area.get_by_role("link",name="Consultar o formulário para enviar minha nota").click()
    assert urlsplit(p.url).path=="/formulario"
    p.wait_for_load_state("load")
    p.evaluate("document.fonts.ready")
    assert p.evaluate("document.documentElement.scrollWidth")==largura
    assert not externas and not err,(externas,err)
    p.close()


if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura,js in [(320,False),(360,True),(390,False),(768,True),(1280,True)]:
            verificar(browser,sys.argv[1].rstrip("/"),largura,js)
            print(f"{largura}px JS={js}: teclado, monitoria, família e contribuição sem contato externo",flush=True)
        browser.close()
