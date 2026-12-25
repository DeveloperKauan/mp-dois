"""Anda pelo site como um aluno e confere todas as telas no Chromium.

    python tests/browser_percurso.py http://127.0.0.1:8000

CHROMIUM_PATH é opcional. Todo pedido para fora do site é bloqueado: nada chega a grupo, Vunesp ou universidade."""
import os
import re
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

CURSO, NOME = "6a1ee0bdb1bc744f", "Medicina"
TELAS = ("/", "/inicio", "/salvos", "/monitoria", "/novidades", "/agenda", "/sobre", "/dados", "/formulario",
         "/cursos-e-vagas", "/cursos-e-vagas?q=psicologia", "/cursos-e-vagas?aba=chamadas", "/ofertas/2026/" + CURSO,
         "/calculadora", "/nota-final", "/analises", "/analises/30-acertos-em-2025", "/estudar", "/estudar/provas",
         "/estudar/redacao", "/estudar/edital", "/estudar/leituras", "/estudar/vestibulares", "/estudar/apoio",
         "/prepara", "/pagina-que-nao-existe")
# Largura, altura e tamanho do texto: muita gente usa a letra do celular aumentada.
APARELHOS = ((320, 640, 100), (390, 844, 100), (390, 844, 200), (740, 360, 100), (820, 1180, 100), (1280, 800, 100))
MEDIR = """() => {
  const visivel = e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
  const nome = e => e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || e.labels?.length;
  return {sobra: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          titulos: [...document.querySelectorAll('h1')].filter(visivel).length,
          sem_nome: [...document.querySelectorAll('input:not([type=hidden]),select,textarea')].filter(e => visivel(e) && !nome(e))
            .concat([...document.querySelectorAll('a[href],button')].filter(e => visivel(e) && !nome(e) && !e.textContent.trim() && !e.querySelector('img[alt]')))
            .map(e => e.outerHTML.slice(0, 90))};
}"""


def abrir(navegador, base, largura, altura, **opcoes):
    celular = largura < 768
    contexto = navegador.new_context(viewport=dict(width=largura, height=altura), is_mobile=celular, has_touch=celular, **opcoes)
    contexto.route(lambda url: urlsplit(url).netloc != urlsplit(base).netloc, lambda rota: rota.abort())
    pagina, erros = contexto.new_page(), []
    pagina.set_default_timeout(6000)
    pagina.on("pageerror", lambda e: erros.append(f"{pagina.url}: {e}"))
    return contexto, pagina, erros


def telas(navegador, base):
    for largura, altura, texto in APARELHOS:
        contexto, p, erros = abrir(navegador, base, largura, altura, reduced_motion="reduce")
        for rota in TELAS:
            r = p.goto(base + rota, wait_until="load")
            assert r.status == (404 if "nao-existe" in rota else 200), (rota, r.status)
            if texto != 100:
                p.evaluate("t => document.documentElement.style.fontSize = t + '%'", texto)
            p.evaluate("document.fonts.ready")
            m = p.evaluate(MEDIR)
            assert m["sobra"] <= 0 and m["titulos"] == 1 and not m["sem_nome"], (rota, largura, texto, m)
        assert not erros, erros
        contexto.close()
        print(f"{largura}x{altura}, letra {texto}%: {len(TELAS)} telas certas", flush=True)


def aluno(navegador, base, largura, altura):
    """Curso, nota e monitoria: o caminho que o site quer que todo mundo faça."""
    contexto, p, erros = abrir(navegador, base, largura, altura, permissions=["clipboard-read", "clipboard-write"])
    menu = "nav.barra" if largura < 768 else "header nav.rotas"
    p.goto(base + "/")
    expect(p.locator(".heroi [data-grupo-monitoria]").first).to_have_attribute("href", re.compile("^https://(chat.whatsapp.com|discord.gg)/"))

    p.locator(f"{menu} a[href='/cursos-e-vagas']").click()
    procura = p.locator("#procura [name=q]")
    procura.fill("medicina bauru")
    p.locator("#procura").get_by_role("option").filter(has_text="Bauru").first.click()
    p.wait_for_url("**/ofertas/2026/" + CURSO)
    expect(p.locator("h1")).to_contain_text(NOME)
    p.locator("[data-quero]").first.click()
    expect(p.locator("[data-meu-curso-nome]")).to_contain_text(NOME)

    p.locator(f"{menu} a[href='/calculadora']").click()
    expect(p.locator("[data-curso-nome]")).to_contain_text(NOME)
    segue = p.locator("[data-segue]")
    respostas = {"curso": CURSO, "conclusao": "2026", "calcular": "1", "s1_modo": "materias", "s2_modo": "total", "s2_total": "51", "s3_modo": "pendente"}
    if not p.locator("#etapa-1").is_visible():
        segue.click()
    for campo in p.locator("#etapa-1 [data-parte=materias] input[data-max]").all():
        respostas[campo.get_attribute("name")] = valor = str(int(campo.get_attribute("data-max")) // 2)
        campo.fill(valor)
    segue.click()
    p.locator("[name=s2_modo][value=total]").check()
    p.fill("[name=s2_total]", respostas["s2_total"])
    segue.click()
    p.locator("[name=s3_modo][value=pendente]").check()
    segue.click()
    expect(p.locator("#etapa-red")).to_be_visible()
    expect(segue).to_have_text(re.compile("Ver minha nota"))
    segue.click()
    servidor = contexto.request.post(base + "/calculadora", form=respostas).text()
    nota = re.search(r"data-nota>([\d,]+)<", servidor).group(1)
    expect(p.locator("[data-nota]").first).to_have_text(nota)

    p.locator("#resultado [data-abre=levar]").click()
    mensagem = p.locator("#levar [data-mensagem-texto]")
    expect(mensagem).to_have_value(re.compile(re.escape(nota)))
    with contexto.expect_page() as grupo:
        p.locator("#levar [data-mensagem-ir]").click()
    assert "whatsapp" in grupo.value.url or "discord" in grupo.value.url or grupo.value.url.startswith(("about:", "chrome-error:")), grupo.value.url
    grupo.value.close()
    assert p.evaluate("navigator.clipboard.readText()") == mensagem.input_value()
    p.keyboard.press("Escape")
    expect(p.locator("#levar")).to_be_hidden()

    p.goto(base + "/inicio")
    expect(p.locator("main")).to_contain_text(NOME)
    assert nota not in p.url and not erros, (p.url, erros)
    contexto.close()
    print(f"Curso, nota {nota} e monitoria em {largura}px: chegou", flush=True)


def teclado(navegador, base):
    contexto, p, erros = abrir(navegador, base, 1280, 800, reduced_motion="reduce")
    p.goto(base + "/ofertas/2026/" + CURSO)
    p.keyboard.press("Tab")
    expect(p.get_by_role("link", name="Pular para o conteúdo")).to_be_focused()
    p.keyboard.press("Enter")
    assert p.evaluate("document.activeElement.id") == "conteudo"
    for botao, janela in (("main [data-abre=levar]", "#levar"), ("[data-abrir-dados]", "[data-dados]")):
        alvo = p.locator(botao).first
        alvo.focus()
        p.keyboard.press("Enter")
        expect(p.locator(janela)).to_be_visible()
        for _ in range(12):
            p.keyboard.press("Tab")
            assert p.evaluate("j => document.activeElement === document.body || document.querySelector(j).contains(document.activeElement)", janela), botao
        p.keyboard.press("Escape")
        expect(p.locator(janela)).to_be_hidden()
        expect(alvo).to_be_focused()
    assert not erros, erros
    contexto.close()
    print("Teclado: atalho, janelas e volta do foco certos", flush=True)


if __name__ == "__main__":
    base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        aluno(navegador, base, 390, 844)
        aluno(navegador, base, 1280, 800)
        teclado(navegador, base)
        telas(navegador, base)
        navegador.close()
