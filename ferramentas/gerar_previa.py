"""Desenha as imagens que aparecem quando alguém manda um link do site.

static/compartilhar.png vale para o site todo; static/compartilhar-vagas.png, para os cursos.
Usa os mascotes, as letras e as cores do próprio site, sem servidor ligado. Requer Playwright.

    python ferramentas/gerar_previa.py
"""
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

ENDERECO = "http://previa.local"
MOLDE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<link rel="stylesheet" href="/static/mp/base.css"><link rel="stylesheet" href="/static/mp/nuno.css"><link rel="stylesheet" href="/static/mp/vaga.css">
<style>
body{width:1200px;height:630px;margin:0;padding:0;position:relative;overflow:hidden;background:#fffaf4}
.marca{position:absolute;display:flex;align-items:center;gap:14px;font:italic 900 30px/.9 var(--titulo);letter-spacing:-.05em;color:#1a1210}
.marca img{width:66px}
h1,p{position:absolute}
p{font-size:30px;line-height:1.25;font-weight:700}
body>.nuno{position:absolute}.nuno svg{width:100%;display:block}
</style>
{% from 'partes/nuno.html' import personagem %}{% from 'partes/vaga.html' import cena %}
{% macro marca() %}<div class="marca"><img src="/static/logo-nuno.svg" alt="">Meu<br>Provão</div>{% endmacro %}
<body>"""
IMAGENS = {
    "compartilhar": """<style>
.marca{left:64px;top:44px}
h1{left:64px;top:304px;width:700px;font-size:84px;line-height:.93}
p{left:66px;top:558px}
.guia{right:44px;top:-2px;width:424px}
.cerebro{right:270px;top:362px;width:236px}
.arquivo{right:44px;top:378px;width:236px}
</style>{{ marca() }}
<h1>Quem já entrou ajuda você a entrar</h1><p>Monitoria gratuita do Provão Paulista</p>
<div class="nuno cerebro">{{ personagem('cerebro', 'oculos', sombra=false) }}</div>
<div class="nuno arquivo">{{ personagem('arquivo', 'feliz', sombra=false) }}</div>
<div class="nuno guia">{{ personagem('nuvem', 'feliz', sombra=false, fita=true) }}</div>""",
    "compartilhar-vagas": """<style>
.marca{left:640px;top:44px}
.v-cena{position:absolute;left:0;top:0;width:580px;height:630px;aspect-ratio:auto}
.v-cena>svg{border-radius:0}
.v-noite .v-nuno{left:57%;bottom:514px;width:158px}
h1{left:640px;top:170px;width:520px;font-size:77px;line-height:.93}
p{left:642px;top:486px;width:480px}
</style>{{ cena(pessoas) }}{{ marca() }}
<h1>Quanta gente quer a mesma vaga que você?</h1><p>Veja os candidatos por vaga de {{ total }} cursos do Provão Paulista</p>""",
}


def desenhar(pasta=RAIZ / "static"):
    from flask import render_template_string

    from app import app
    import disputa
    cursos = disputa.cursos()
    with app.test_request_context():
        paginas = {f"/{nome}": render_template_string(MOLDE + corpo, total=len(cursos), pessoas=max(o["taxa"] for o in cursos.values()))
                   for nome, corpo in IMAGENS.items()}
    cliente = app.test_client()

    def responder(rota):
        caminho = urlsplit(rota.request.url).path
        if caminho in paginas:
            return rota.fulfill(body=paginas[caminho], content_type="text/html; charset=utf-8")
        r = cliente.get(caminho)
        return rota.fulfill(status=r.status_code, body=r.data, content_type=r.content_type)

    with sync_playwright() as pw:
        navegador = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        pagina = navegador.new_page(viewport={"width": 1200, "height": 630}, reduced_motion="reduce")
        pagina.route(ENDERECO + "/**", responder)
        for nome in IMAGENS:
            pagina.goto(f"{ENDERECO}/{nome}", wait_until="networkidle")
            pagina.evaluate("document.fonts.ready")
            pagina.screenshot(path=str(Path(pasta) / f"{nome}.png"))
        navegador.close()


if __name__ == "__main__":
    desenhar(*sys.argv[1:2])
