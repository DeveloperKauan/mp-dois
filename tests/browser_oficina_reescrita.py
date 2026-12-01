"""Oficina: a edição acontece só na folha, com cópia manual se não houver JS."""
import os
import sys

from playwright.sync_api import expect, sync_playwright


def verificar(browser, base, largura, js):
    p = browser.new_page(viewport={"width": largura, "height": 860}, java_script_enabled=js)
    requisicoes = []
    p.on("request", lambda req: requisicoes.append((req.url, req.post_data)))
    try:
        assert p.goto(base + "/estudar/redacao").ok
        editor = p.locator("#rascunho-redacao")
        original = "A turma compara as fontes. Isso ajuda. Isso ajuda."
        nova = "A turma identifica quem publicou a mensagem."
        editor.fill(original)
        p.get_by_text("Reescrever um trecho", exact=True).click()
        antes, depois = p.locator("#trecho-antes"), p.locator("#trecho-depois")
        antes.fill("Isso ajuda.")
        depois.fill(nova)
        if js:
            trocar = p.get_by_role("button", name="Trocar trecho no rascunho")
            aviso = p.locator("#aviso-reescrita")
            trocar.click()
            expect(aviso).to_contain_text("mais de uma vez")
            expect(editor).to_have_value(original)
            antes.fill("Não existe.")
            trocar.click()
            expect(aviso).to_contain_text("Não encontrei")
            antes.fill("A turma compara as fontes.")
            trocar.click()
            expect(editor).to_have_value(nova + " Isso ajuda. Isso ajuda.")
            with p.expect_download() as download:
                p.get_by_role("button", name="Baixar rascunho").click()
            assert download.value.path().read_text() == nova + " Isso ajuda. Isso ajuda."
            p.get_by_role("button", name="Desfazer troca").click()
            expect(editor).to_have_value(original)
            depois.fill("")
            editor.focus()
            editor.evaluate("(e) => e.setSelectionRange(e.value.lastIndexOf('Isso ajuda.'), e.value.length)")
            p.get_by_role("button", name="Revisar trecho selecionado").click()
            expect(antes).to_have_value("Isso ajuda.")
            depois.fill("Última frase.")
            trocar.click()
            expect(editor).to_have_value("A turma compara as fontes. Isso ajuda. Última frase.")
            editor.fill("Alteração manual.")
            expect(p.get_by_role("button", name="Desfazer troca")).to_have_count(0)
        else:
            expect(p.get_by_text("Compare as duas versões.", exact=False)).to_be_visible()
            expect(p.get_by_role("button", name="Trocar trecho no rascunho")).to_have_count(0)
            editor.fill(nova)
            expect(editor).to_have_value(nova)
        assert p.evaluate("document.documentElement.scrollWidth") == largura
        assert all(not body and "/redacao/listar" not in url and "rascunho=" not in url
                   for url, body in requisicoes)
    finally:
        p.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for w in (320, 1440):
            for js in (False, True):
                verificar(b, sys.argv[1].rstrip("/"), w, js)
        b.close()
    print("Oficina: quatro cenários, edição e desfazer, download e privacidade.")
