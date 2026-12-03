"""Aceite local B08: meta de treino, oficina e oferta. Dados sintéticos; nenhum envio externo."""
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import expect, sync_playwright


def percurso(browser, base, largura, js, bloquear_storage=False):
    p = browser.new_page(viewport={"width": largura, "height": 800}, java_script_enabled=js,
                         reduced_motion="reduce", is_mobile=largura < 768, has_touch=largura < 768)
    if bloquear_storage:
        p.add_init_script("Object.defineProperty(window, 'localStorage', {get(){throw Error('indisponível')}})")
    navegacoes = []
    p.on("request", lambda req: navegacoes.append(req) if req.is_navigation_request() else None)
    p.goto(base)
    if largura == 360:
        img = os.environ.get('CAPTURAS_PROTO')
        if img:
            p.screenshot(path=str(Path(img) / 'inicio-360.png'))
    p.get_by_role("link", name="Abrir calculadora").click()
    expect(p.get_by_label("Qual é sua trajetória?")).to_have_value("")
    p.get_by_label("Qual é sua trajetória?").select_option("regular_2027")
    p.get_by_role("button", name="Aplicar trajetória").click()
    p.locator("#p1").fill("55")
    p.locator("#p2").fill("56")
    p.get_by_role("button", name="Atualizar meu cenário").click()
    expect(p.locator("#resultado")).to_be_in_viewport()
    expect(p.locator(".plan-marcador")).to_contain_text("Sem resultado")
    expect(p.locator(".plan-limite")).to_contain_text("não dão a nota oficial de ingresso em 2028")
    p.get_by_label("Minha meta no Seriado III").fill("62")
    p.get_by_label("Na redação, quero").select_option("reescrita")
    p.get_by_role("button", name="Atualizar minha meta").click()
    expect(p.locator(".plan-marcador")).to_contain_text("62 acertos")
    expect(p.locator("#p3")).to_have_value("")
    expect(p.locator("#resultado")).to_be_in_viewport()
    assert p.evaluate("document.documentElement.scrollWidth") == largura
    if os.environ.get('CAPTURAS_PROTO') and largura in (360, 1280):
        p.screenshot(path=str(Path(os.environ['CAPTURAS_PROTO']) / f'cenario-{largura}.png'))
    p.get_by_role("button", name="Praticar redação na oficina").click()
    expect(p.locator("#pratica-do-plano")).to_be_in_viewport()
    expect(p.locator("#foco-da-oficina")).to_have_text("Reescrever um trecho")
    expect(p.locator("#mesa-reescrita")).to_have_attribute("open", "")
    p.locator("#rascunho-redacao").fill("Exemplo fictício que deve ficar no navegador.")
    p.get_by_role("button", name="Voltar ao meu cenário").click()
    expect(p.get_by_label("Minha meta no Seriado III")).to_have_value("62")
    expect(p.get_by_label("Na redação, quero")).to_have_value("reescrita")
    p.get_by_label("Curso, cidade ou instituição").fill("Medicina Bauru")
    with p.expect_response(lambda r: urlsplit(r.url).path == "/cursos-e-vagas") as busca:
        p.get_by_label("Curso, cidade ou instituição").press("Enter")
    assert busca.value.request.method == "POST"
    assert busca.value.headers["cache-control"] == "private, no-store"
    p.get_by_role("button", name="Medicina (Bacharelado)", exact=True).click()
    oferta = "/ofertas/2026/6a1ee0bdb1bc744f"
    assert urlsplit(p.url).path == oferta
    expect(p.get_by_text("Sua meta pessoal no Seriado III:", exact=False)).to_contain_text("62 acertos")
    p.wait_for_load_state("load")
    p.evaluate("document.fonts.ready")
    assert p.evaluate("document.documentElement.scrollWidth") == largura
    if os.environ.get('CAPTURAS_PROTO') and largura == 360:
        p.locator("#titulo-recorte-cenario").scroll_into_view_if_needed()
        p.screenshot(path=str(Path(os.environ['CAPTURAS_PROTO']) / 'ficha-360.png'))
    p.get_by_role("button", name="Voltar ao meu cenário", exact=True).click()
    expect(p.locator("#p1")).to_have_value("55")
    expect(p.locator("#p2")).to_have_value("56")
    p.get_by_label("Minha meta no Seriado III").fill("64")
    p.get_by_role("button", name="Atualizar minha meta").click()
    p.get_by_role("button", name="Voltar à oferta selecionada").click()
    assert urlsplit(p.url).path == oferta
    expect(p.get_by_text("Sua meta pessoal no Seriado III:", exact=False)).to_contain_text("64 acertos")
    assert p.evaluate("document.documentElement.scrollWidth") == largura
    for req in navegacoes:
        parsed = urlsplit(req.url)
        assert parsed.netloc == urlsplit(base).netloc
        assert not {"p1","p2","p3","red","meta","meta_pessoal_iii","pratica_redacao"}.intersection(parse_qs(parsed.query))
        assert "Exemplo fictício" not in (req.post_data or "") and "Exemplo+fict" not in (req.post_data or "")
    p.close()


def retomar_historico(browser, base):
    # O cenário deste teste foi gravado antes de trocar o lote; a meta estava ligada à referência.
    p = browser.new_page(viewport={"width": 390, "height": 800})
    p.goto(base)
    p.evaluate("""localStorage.setItem('meu-provao.cenario.v1', JSON.stringify({versao:'fixture-antiga',
                    valores:[['coorte','historico_2025'],['p1','55'],['p2','56'],['referencia','antiga'],['meta','75']]}))""")
    p.goto(base+"/planejar")
    p.get_by_role("button", name="Retomar cenário salvo neste aparelho").click()
    expect(p.locator("#p1")).to_have_value("55")
    expect(p.locator("#meta")).to_have_value("")
    expect(p.locator(".plan-pares")).to_have_count(0)
    p.get_by_role("link", name="Limpar cenário").click()
    expect(p.locator("#p1")).to_have_value("")
    p.goto(base+"/planejar")
    expect(p.get_by_role("button", name="Retomar cenário salvo neste aparelho")).to_have_count(0)
    p.close()


def retomar_so_por_acao(browser, base):
    p = browser.new_page(viewport={"width": 390, "height": 800})
    p.goto(base + "/planejar?coorte=regular_2027")
    p.locator("#p1").fill("55")
    p.locator("#p2").fill("56")
    p.get_by_role("button", name="Atualizar meu cenário").click()
    expect(p.get_by_text("Cenário salvo neste navegador.", exact=False)).to_be_visible()
    p.goto(base + "/planejar?coorte=regular_2027")
    retomar = p.get_by_role("button", name="Retomar cenário salvo neste aparelho")
    expect(retomar).to_be_visible()
    expect(p.locator("#p1")).to_have_value("")
    expect(p.locator("#p2")).to_have_value("")
    p.get_by_label("Qual é sua trajetória?").select_option("regular_2028")
    p.get_by_role("button", name="Aplicar trajetória").click()
    p.get_by_label("Qual é sua trajetória?").select_option("regular_2027")
    p.get_by_role("button", name="Aplicar trajetória").click()
    expect(p.locator("#p1")).to_have_value("")
    expect(p.locator("[data-retomar] input")).to_have_count(0)
    retomar.click()
    expect(p.locator("#p1")).to_have_value("55")
    expect(p.locator("#p2")).to_have_value("56")
    p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        opts = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        browser = pw.chromium.launch(**opts)
        for largura, js, storage in [(320,False,False),(360,False,False),(390,True,True),(768,True,False),(1280,True,False)]:
            percurso(browser,sys.argv[1].rstrip("/"),largura,js,storage)
            print(f"{largura}px · JS={js} · storage bloqueado={storage}: meta 62/oficina/Bauru/64 na mesma ficha",flush=True)
        retomar_historico(browser, sys.argv[1].rstrip("/"))
        retomar_so_por_acao(browser, sys.argv[1].rstrip("/"))
        print("Retomar lote anterior: referência e meta derivada não reaproveitadas; limpeza conferida.")
        browser.close()
