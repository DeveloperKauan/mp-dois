"""Verifica fonte raiz ampliada no Chromium, incluindo navegação sem JS.

Com o Flask de testes rodando:
    python tests/browser_fonte_ampliada.py http://127.0.0.1:8000
CHROMIUM_PATH é opcional. A ampliação testa texto a 200%, não o zoom de página.
"""

import os
import sys

from playwright.sync_api import expect, sync_playwright


ROTAS = ("/", "/estudar", "/estudar/provas", "/sobre", "/planejar",
         "/cursos-e-vagas", "/nota-final", "/provao-2026")
CONFIGURACOES = ((320, 100, False), (320, 200, False), (390, 200, True),
                 (1280, 100, True))


def conferir(navegador, base, rota, largura, escala, js):
    pagina = navegador.new_page(
        viewport={"width": largura, "height": 820},
        is_mobile=largura < 768, has_touch=largura < 768,
        java_script_enabled=js, reduced_motion="reduce",
    )
    try:
        resposta = pagina.goto(base + rota, wait_until="load")
        assert resposta and resposta.ok, rota
        if escala == 200:
            pagina.evaluate("document.documentElement.style.setProperty('font-size', '200%', 'important')")
            expect(pagina.locator("html")).to_have_css("font-size", "32px")
        pagina.evaluate("document.fonts.ready")
        expect(pagina.locator("main h1")).to_be_visible()
        assert pagina.evaluate("document.documentElement.scrollWidth") <= largura + 1, (rota, largura, escala, js)

        pular = pagina.get_by_role("link", name="Pular para o conteúdo")
        pagina.keyboard.press("Tab")
        expect(pular).to_be_focused()
        assert pular.evaluate(
            """el => {
                const r = el.getBoundingClientRect();
                return el.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
            }"""
        ), (rota, largura, escala, "atalho atrás do cabeçalho")
        # O calendário atualiza o foco ao receber o hash, depois do foco nativo.
        if js:
            pagina.evaluate("window.addEventListener('hashchange', () => window.atalhoAtivo = true, {once:true})")
        pagina.keyboard.press("Enter")
        if js:
            pagina.wait_for_function("window.atalhoAtivo", timeout=2500)
        assert pagina.evaluate("document.activeElement.id") == "conteudo", rota

        menu = pagina.locator(".mp-menu summary")
        menu.focus()
        pagina.keyboard.press("Enter")
        atalhos = pagina.locator(".mp-menu li :is(a,button):visible")
        expect(atalhos.first).to_be_visible()
        assert pagina.evaluate("document.documentElement.scrollWidth") <= largura + 1, (rota, largura, escala, "menu aberto")
        for link in atalhos.all():
            caixa = link.bounding_box()
            assert caixa and caixa["x"] >= -1 and caixa["x"] + caixa["width"] <= largura + 1
            assert caixa["height"] >= 44, (rota, largura, link.inner_text(), caixa)
        pagina.keyboard.press("Tab")
        expect(atalhos.first).to_be_focused()
        if js:
            pagina.keyboard.press("Escape")
            expect(menu).to_be_focused()
        else:
            menu.focus()
            pagina.keyboard.press("Enter")
        expect(atalhos.first).to_be_hidden()
    finally:
        pagina.close()


if __name__ == "__main__":
    base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    with sync_playwright() as runtime:
        opcoes = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        navegador = runtime.chromium.launch(**opcoes)
        for largura, escala, js in CONFIGURACOES:
            for rota in ROTAS:
                conferir(navegador, base, rota, largura, escala, js)
            print(f"{largura}px, texto {escala}%, JS={js}: {len(ROTAS)} páginas OK")
        navegador.close()
