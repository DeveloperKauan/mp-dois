"""Anda pelo site como um aluno e confere todas as telas no Chromium.

    python tests/browser_percurso.py http://127.0.0.1:8000

CHROMIUM_PATH é opcional. Todo pedido para fora do site é bloqueado: nada chega a grupo, Vunesp ou universidade."""
import os
import re
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

CURSO, NOME = "6a1ee0bdb1bc744f", "Medicina"
TELAS = ("/", "/inicio", "/salvos?ids=c1b4f548dfc53212," + CURSO, "/monitoria", "/monitoria?correcao=" + CURSO, "/novidades",
         "/agenda", "/sobre", "/formulario", "/cursos-e-vagas", "/cursos-e-vagas?q=psicologia", "/cursos-e-vagas?aba=chamadas",
         "/ofertas/2026/" + CURSO, "/calculadora", "/analises", "/analises/30-acertos-em-2025", "/estudar", "/estudar/provas",
         "/estudar/redacao", "/estudar/edital", "/prepara", "/pagina-que-nao-existe",
         "/cursos-e-vagas/fatec", "/cursos-e-vagas/medicina", "/cursos-e-vagas/usp", "/nota-de-corte-provao-paulista",
         "/provao-paulista", "/guia-vestibulares", "/provas-anteriores", "/calculadora/enem-sisu")
# Largura, altura, tamanho do texto e JavaScript: muita gente usa a letra do celular aumentada, e às vezes o script não chega.
APARELHOS = ((320, 640, 100, True), (360, 740, 100, True), (390, 844, 100, True), (390, 844, 130, True), (390, 844, 200, True),
             (740, 360, 100, True), (820, 1180, 100, True), (861, 1000, 100, True), (1280, 800, 100, True), (320, 640, 100, False), (1280, 800, 100, False))
MEDIR = """() => {
  const visivel = e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
  const nome = e => e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || e.labels?.length;
  return {sobra: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          titulos: [...document.querySelectorAll('h1')].filter(visivel).length,
          sem_nome: [...document.querySelectorAll('input:not([type=hidden]),select,textarea')].filter(e => visivel(e) && !nome(e))
            .concat([...document.querySelectorAll('a[href],button')].filter(e => visivel(e) && !nome(e) && !e.textContent.trim() && !e.querySelector('img[alt]')))
            .map(e => e.outerHTML.slice(0, 90))};
}"""
# Com tudo aberto, acha palavra partida no meio e texto que a moldura cortou. Os dois passam despercebidos em tela grande.
PALAVRAS = """() => {
  for (const d of document.querySelectorAll('details')) { d.removeAttribute('name'); d.open = true; }
  const tela = document.documentElement.clientWidth, ruins = [];
  const textos = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (textos.nextNode()) {
    const no = textos.currentNode, pai = no.parentElement;
    if (!no.data.trim() || !pai.checkVisibility({visibilityProperty: true}) || pai.closest('script, style, option, svg, [aria-hidden=true]')) continue;
    let moldura = null, escondido = false;
    for (let e = pai; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      escondido ||= s.clipPath.startsWith('inset(50%');
      moldura ||= s.overflowX !== 'visible' && e !== document.body && e !== document.documentElement ? {e, s} : null;
    }
    if (escondido) continue;
    for (const palavra of no.data.matchAll(/[^\\s\\-\\/]{3,}/g)) {
      const trecho = document.createRange();
      trecho.setStart(no, palavra.index); trecho.setEnd(no, palavra.index + palavra[0].length);
      const partes = [...trecho.getClientRects()].filter(r => r.width > 1);
      if (!partes.length) continue;
      const partida = Math.abs(partes[0].top - partes.at(-1).top) > 4;
      const cortada = moldura && ['hidden', 'clip'].includes(moldura.s.overflowX) && moldura.s.textOverflow !== 'ellipsis'
        && partes.some(r => r.right > Math.min(tela, moldura.e.getBoundingClientRect().right) + 2);
      if (partida || cortada) ruins.push(`${partida ? 'partida' : 'cortada'}: ${palavra[0]} (${pai.outerHTML.slice(0, 70)})`);
    }
  }
  return ruins.slice(0, 8);
}"""
# Uma peça que se move pode ficar, sem ninguém ver, por cima de um link e engolir o toque. Leva cada alvo ao meio da tela, na ordem
# da página, e vê quem está ali. Bastam três de cada tipo; as janelas ficam com o caminho do aluno, que clica nelas de verdade.
TOQUE = """async () => {
  const quadro = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const nome = e => `${e.tagName}.${e.getAttribute('class') || ''} "${e.textContent.trim().replace(/\\s+/g, ' ').slice(0, 30)}"`;
  const vistos = {}, ruins = [];
  let antes = -1, alvos = 0;
  for (const e of document.querySelectorAll('a[href], button, summary, label, select, textarea')) {
    if (!e.checkVisibility({visibilityProperty: true}) || e.disabled || e.closest('dialog, .pular')) continue;
    const tipo = e.tagName + e.getAttribute('class') + e.parentElement.getAttribute('class');
    if ((vistos[tipo] = (vistos[tipo] || 0) + 1) > 3) continue;
    e.scrollIntoView({block: 'center', inline: 'center', behavior: 'instant'});
    if (Math.abs(scrollY - antes) > 120) { await quadro(); antes = scrollY; }
    const r = [...e.getClientRects()].sort((a, b) => b.width * b.height - a.width * a.height)[0];
    if (!r || r.width < 3 || r.height < 3) continue;
    alvos++;
    const ali = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    if (!ali || !(e.contains(ali) || ali.closest('label')?.control === e)) ruins.push(`${nome(e)} atrás de ${ali ? nome(ali) : 'nada, está fora da tela'}`);
  }
  return {alvos, ruins};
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
    for largura, altura, texto, script in APARELHOS:
        contexto, p, erros = abrir(navegador, base, largura, altura, reduced_motion="reduce", java_script_enabled=script)
        for rota in TELAS:
            r = p.goto(base + rota, wait_until="load")
            assert r.status == (404 if "nao-existe" in rota else 200), (rota, r.status)
            dobras = p.evaluate("[...document.querySelectorAll('[data-dobra-celular]')].map(d => d.open)")
            assert all(aberta == (largura > 760 or not script) for aberta in dobras), ("dobra do celular", rota, largura, script, dobras)
            if texto != 100:
                p.evaluate("t => document.documentElement.style.fontSize = t + '%'", texto)
            if script:
                p.evaluate("document.fonts.ready")
            m = p.evaluate(MEDIR)
            assert m["sobra"] <= 0 and m["titulos"] == 1 and not m["sem_nome"], (rota, largura, texto, script, m)
            if script and texto < 200:
                ruins = p.evaluate(PALAVRAS)
                assert not ruins, (rota, largura, texto, ruins)
                sobra = p.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                assert sobra <= 0, ("sobra para o lado com tudo aberto", rota, largura, texto, sobra)
        assert not erros, erros
        contexto.close()
        print(f"{largura}x{altura}, letra {texto}%, {'com' if script else 'sem'} JavaScript: {len(TELAS)} telas certas", flush=True)


def toque(navegador, base, largura, altura):
    contexto, p, erros = abrir(navegador, base, largura, altura)
    total = 0
    for rota in TELAS:
        p.goto(base + rota, wait_until="load")
        m = p.evaluate(TOQUE)
        assert not m["ruins"], (rota, largura, m["ruins"])
        total += m["alvos"]
    assert not erros, erros
    contexto.close()
    print(f"Toque em {largura}px: {total} links e botões livres", flush=True)


def entrar_no_grupo(contexto, p, botao):
    expect(p.locator(botao)).to_have_attribute("href", re.compile("^https://(chat.whatsapp.com|discord.gg)/"))
    with contexto.expect_page() as grupo:
        p.locator(botao).click()
    assert "whatsapp" in grupo.value.url or "discord" in grupo.value.url or grupo.value.url.startswith(("about:", "chrome-error:")), grupo.value.url
    grupo.value.close()


def achar(navegador, base, largura, altura):
    """Quem chega à página inicial atrás de um curso ou da estimativa da nota acha os dois sem rolar."""
    contexto, p, erros = abrir(navegador, base, largura, altura, reduced_motion="reduce")
    p.goto(base + "/")
    menu = "nav.barra" if largura < 768 else "header nav.rotas"
    na_tela = """e => { const r = e.getBoundingClientRect(), ali = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        return r.top >= 0 && r.bottom <= innerHeight && e.contains(ali); }"""
    for endereco in ("/cursos-e-vagas", "/calculadora"):
        for onde in (".portas", menu):
            assert p.locator(f"{onde} a[href='{endereco}']").evaluate(na_tela), (onde, endereco, largura)

    # O botão do topo busca um curso ali mesmo e abre a página dele.
    p.locator("[data-meu-curso]").click()
    p.locator("#escolher-curso input[type=search]").fill("medicina bauru")
    p.locator("#escolher-curso").get_by_role("option").filter(has_text="Bauru").first.click()
    p.wait_for_url("**/ofertas/2026/" + CURSO)

    # O cartão-resposta: marcar, apagar uma, seguir para a calculadora com o que foi marcado e voltar.
    p.goto(base + "/")
    bolhas, conta, segue = p.locator(".cartao-bolhas label"), p.locator(".cartao-conta"), p.locator("[data-cartao-segue]")
    bolhas.nth(11).click()
    expect(conta).to_contain_text("12 acertos valem 4 pontos")
    bolhas.nth(11).click()
    expect(conta).to_contain_text("11 acertos valem 3,7 pontos")
    p.locator(".cartao-bolhas input:checked").press("ArrowRight")
    expect(conta).to_contain_text("12 acertos valem 4 pontos")
    expect(p.locator(".cartao-bolhas .cheia")).to_have_count(12)
    segue.click()
    p.wait_for_url("**/calculadora#etapa-curso")
    expect(p.locator("[name=s3_lp]")).to_have_value("12")
    p.wait_for_function("JSON.parse(sessionStorage.getItem('mp.nota.v2')).resumo")
    p.goto(base + "/")
    expect(p.locator(".cartao-bolhas .cheia")).to_have_count(12)
    expect(conta).to_contain_text("Você já somou 4 pontos")
    segue.click()
    p.wait_for_url("**/calculadora#resultado")
    expect(p.locator("#resultado")).to_be_visible()
    assert not erros, erros
    contexto.close()
    print(f"Cursos e estimativa achados na primeira tela em {largura}x{altura}", flush=True)


def aluno(navegador, base, largura, altura):
    """Carteirinha, curso, nota e monitoria: o caminho que o site quer que todo mundo faça."""
    contexto, p, erros = abrir(navegador, base, largura, altura, permissions=["clipboard-read", "clipboard-write"])
    menu = "nav.barra" if largura < 768 else "header nav.rotas"
    p.goto(base + "/")
    p.locator(".heroi [data-abre=turma]").click()
    for escolha in ("[name=turma-serie][value='3']", "[name=turma-foco][value=aulas]"):
        p.locator(f"#turma label:has({escolha})").click()
    expect(p.locator("#turma [data-carteira]")).to_contain_text("3ª série")
    entrar_no_grupo(contexto, p, "#turma [data-turma-ir]")
    assert p.evaluate("navigator.clipboard.readText()") == "Oi! Sou da 3ª série e quero começar pelas aulas."
    p.keyboard.press("Escape")
    expect(p.locator("#turma")).to_be_hidden()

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
    entrar_no_grupo(contexto, p, "#levar [data-mensagem-ir]")
    assert p.evaluate("navigator.clipboard.readText()") == mensagem.input_value()
    p.keyboard.press("Escape")
    expect(p.locator("#levar")).to_be_hidden()

    p.goto(base + "/inicio")
    expect(p.locator("main")).to_contain_text(NOME)
    assert nota not in p.url and not erros, (p.url, erros)
    contexto.close()
    print(f"Carteirinha, curso, nota {nota} e monitoria em {largura}px: chegou", flush=True)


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


def media_enem(navegador, base):
    contexto, p, erros = abrir(navegador, base, 390, 844, reduced_motion="reduce")
    p.goto(base + "/calculadora/enem-sisu")
    tentativas = []
    p.on("request", lambda r: tentativas.append(r.url) if r.method == "POST" or r.resource_type in ("fetch", "xhr") else None)
    p.locator("[data-exemplo]").click()
    saida = p.locator(".media-saida")
    expect(saida).to_contain_text("Curso A · Enem 2026 · 741,67")
    expect(saida).to_contain_text("Curso B · Enem 2025 · 791,43")
    p.locator('[data-edicao="2024"]').check()
    expect(saida).to_be_hidden()
    for campo in p.locator('input[data-ano="2024"]').all():
        campo.fill("810,5")
    enviar = p.locator('.media-form [type="submit"]')
    enviar.click()
    expect(saida).to_contain_text("Curso A · Enem 2024 · 810,50")
    expect(saida).to_contain_text("Curso B · Enem 2024 · 810,50")
    redacao = p.get_by_label("Redação 2024", exact=True)
    redacao.fill("0")
    enviar.click()
    expect(redacao).to_be_focused()
    expect(saida).to_be_hidden()
    redacao.fill("810,5")
    for campo in p.locator('[data-peso="A"]').all():
        campo.fill("0")
    enviar.click()
    expect(p.locator(".media-erro")).to_contain_text("maior que zero")
    p.locator('.media-form [type="reset"]').click()
    expect(p.locator(".media-erro")).to_be_empty()
    expect(p.locator('[data-edicao="2024"]')).not_to_be_checked()
    assert not erros and not tentativas, (erros, tentativas)
    contexto.close()
    print("Enem e Sisu OK. Dois cursos, três anos, vírgula, erros e cálculo local.", flush=True)


if __name__ == "__main__":
    base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        media_enem(navegador, base)
        achar(navegador, base, 390, 664)
        achar(navegador, base, 360, 640)
        achar(navegador, base, 1280, 720)
        aluno(navegador, base, 390, 844)
        aluno(navegador, base, 1280, 800)
        teclado(navegador, base)
        toque(navegador, base, 390, 844)
        toque(navegador, base, 1280, 800)
        telas(navegador, base)
        navegador.close()
