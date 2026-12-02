"""Inventário visual de laboratório; não substitui teclado/leitor de tela manuais."""
import json
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROTAS = (
    "/", "/planejar", "/planejar?coorte=regular_2027", "/calculadora",
    "/cursos-e-vagas", "/cursos-e-vagas?q=Enfermagem+Botucatu&grupo_vagas=B",
    "/cursos-e-vagas?aba=chamadas", "/ofertas/2026/6a1ee0bdb1bc744f", "/nota-final",
    "/formulario", "/estudar", "/estudar/provas?serie=3", "/estudar/redacao",
    "/estudar/vestibulares", "/estudar/edital", "/estudar/leituras", "/estudar/apoio",
    "/provao-2026", "/sobre#fontes", "/analises", "/analises/30-acertos-em-2025",
    "/pagina-inexistente",
)

CONTROLES = """() => {
  const tags = ['a[href]', 'button', 'input:not([type=hidden])',
                'select', 'textarea', 'summary'];
  const vistos = Object.fromEntries(tags.map(k => [k, 0]));
  const semRotulo = [];
  for (const tag of tags) {
    for (const el of document.querySelectorAll(tag)) {
      if (!el.getClientRects().length || getComputedStyle(el).visibility === 'hidden') continue;
      vistos[tag] += 1;
      const rotulo = el.labels?.length || el.getAttribute('aria-label') ||
            el.getAttribute('aria-labelledby');
      if (['input:not([type=hidden])','select','textarea'].includes(tag) && !rotulo) {
        semRotulo.push(el.getAttribute('name') || el.id || el.tagName.toLowerCase());
      }
    }
  }
  return {overflow: document.documentElement.scrollWidth > innerWidth, controles: vistos,
          main: document.querySelectorAll('main').length, h1: document.querySelectorAll('main h1').length,
          sem_rotulo: semRotulo};
}"""


def main():
    base = sys.argv[1].rstrip("/")
    if urlsplit(base).hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise SystemExit("Use apenas servidor local sem dados de alunos.")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for largura in (320, 360, 390, 768, 1280):
            for js in (False, True):
                pagina = browser.new_page(viewport={"width": largura, "height": 800},
                    is_mobile=largura < 768, has_touch=largura < 768, java_script_enabled=js,
                    reduced_motion="reduce")
                for rota in ROTAS:
                    resposta = pagina.goto(base + rota, wait_until="load")
                    dados = pagina.evaluate(CONTROLES)
                    print(json.dumps({"rota": rota, "largura": largura, "js": js,
                        "http": resposta.status, **dados}, ensure_ascii=False))
                pagina.close()
        browser.close()


if __name__ == "__main__":
    main()
