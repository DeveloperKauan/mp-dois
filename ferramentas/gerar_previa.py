"""Renderize a prévia social com o próprio hero. Requer servidor local e Playwright."""
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


def renderizar(base):
    destino = Path(__file__).resolve().parents[1] / "static" / "compartilhar.png"
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        pagina = navegador.new_page(viewport={"width": 1200, "height": 630}, reduced_motion="reduce")
        pagina.goto(base, wait_until="networkidle")
        pagina.add_style_tag(content="""
            .mp-cabecalho, .lp-acoes, .busca-curso, .lp-rapido {display:none}
            .lp-hero-miolo {min-height:630px; width:calc(100% - 132px)}
            .lp-hero .lp-texto {padding:0}
            .lp-intro {font-size:25px; max-width:31ch; margin:32px 0 0}
            .lp-chamada {font-size:17px; margin:0 0 22px}
            .lp-texto .mp-logo {display:inline-flex; align-items:center; gap:8px;
                font:italic 900 34px/.92 MontserratMP; color:#1a1210; text-decoration:none;
                letter-spacing:-.05em; margin:0 0 58px}
            .lp-texto .mp-logo img {width:74px;height:auto}
            .lp-hero .lp-colagem .nuno {width:86%; bottom:6%; left:5%}
        """)
        pagina.evaluate('document.querySelector(".lp-texto").prepend(document.querySelector(".mp-logo"))')
        pagina.evaluate("document.fonts.ready")
        pagina.screenshot(path=str(destino))
        pagina.set_viewport_size({"width": 180, "height": 180})
        pagina.add_style_tag(content=".lp-texto .mp-logo img {position:fixed;inset:0;z-index:100;width:180px;height:180px;background:#fffaf4}")
        pagina.locator(".mp-logo img").screenshot(path=str(destino.with_name("icone-nuno.png")))
        navegador.close()


if __name__ == "__main__":
    renderizar(sys.argv[1])
