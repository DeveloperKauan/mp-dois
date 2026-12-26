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
{% from 'partes/nuno.html' import personagem, rosto %}{% from 'partes/vaga.html' import cena %}
{% macro marca() %}<div class="marca"><img src="/static/logo-nuno.svg" alt="">Meu<br>Provão</div>{% endmacro %}
<body>"""
IMAGENS = {
    "compartilhar": """<link rel="stylesheet" href="/static/mp/figuras.css"><link rel="stylesheet" href="/static/mp/lousa.css">
{% from 'partes/lousa.html' import lousa %}<style>
body{background:#d90a0a;color:#fff}
body::before{content:"";position:absolute;inset:0;background:#c70808;clip-path:polygon(0 12%,24% 0,58% 0,38% 31%,64% 52%,100% 34%,100% 78%,70% 100%,30% 100%,0 74%,19% 47%)}
.marca{left:54px;top:50px;color:#fff}.marca .nuno{width:92px}
h1{left:52px;top:172px;font-size:119px;line-height:.84;letter-spacing:-.055em}h1 span{display:block;width:max-content}
.fim{left:58px;top:404px;font:italic 900 43px/1 var(--titulo);letter-spacing:-.045em;white-space:nowrap}
.diz{left:58px;top:474px;width:500px;font-size:29px;line-height:1.36}
.lousa{position:absolute;right:46px;top:58px;width:554px}.lousa-cena:not([data-cena=aulas]){display:none}.lousa-pausa{display:none}
.lousa-frase{position:static;min-height:0;padding:12px 18px 14px;font-size:24px}
</style><div class="marca">{{ rosto('feliz') }}Meu<br>Provão</div>
<h1><span>Cursinho</span><span>de graça</span></h1><p class="fim">para o Provão Paulista</p>
<p class="diz">Aulas, questões resolvidas e apoio até a matrícula, com universitários.</p>{{ lousa() }}""",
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


CARTAO = """<style>
.marca{left:60px;top:48px}
body::before{content:"";position:absolute;inset:0;background:#d90a0a;clip-path:polygon(69% 0,100% 0,100% 100%,56% 100%,68% 55%,58% 55%)}
h1{left:56px;top:172px;font-size:108px;line-height:.98;letter-spacing:-.06em}
h1 em{color:#bd0b0b}
p{left:62px;top:435px;width:560px;font-size:34px;line-height:1.3}
body>.nuno{width:500px;right:4px;top:126px;transform:rotate(7deg)}
</style>{{ marca() }}"""
IMAGENS["compartilhar-enem"] = CARTAO + """
<h1>Média do<br><em>Enem</em></h1><p>Compare os pesos de dois cursos para o Sisu 2027.</p>
{{ personagem('cerebro', 'oculos', sombra=false) }}"""
IMAGENS["compartilhar-vestibulares"] = CARTAO + """
<style>h1{font-size:94px}</style>
<h1>Vestibulares<br><em>2027</em></h1><p>Onde usar a nota do Enem? Veja as formas de ingresso.</p>
{{ personagem('nuvem', 'feliz', sombra=false, capelo=true) }}"""
IMAGENS["compartilhar-provas"] = CARTAO + """
<h1>Provas e<br><em>gabaritos</em></h1><p>Treine com provas do Enem e de vestibulares de todo o Brasil.</p>
{{ personagem('arquivo', 'feliz', sombra=false) }}"""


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
