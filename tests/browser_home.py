"""Smoke test da home com Chromium/Playwright e um servidor Flask local.

Rode a aplicação primeiro. Depois:
  python tests/browser_home.py http://127.0.0.1:8000
Informe CHROMIUM_PATH se estiver usando um Chromium instalado fora do Playwright.
A página usa só os agregados reais do repositório, sem consultas ao Supabase.
"""

import os
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright


def rotas(chromium, url):
    for largura in (320, 360, 768, 1280):
        pagina = chromium.new_page(
            viewport={"width": largura, "height": 820}, is_mobile=largura < 768, has_touch=largura < 768
        )
        rede = []
        pagina.on("request", lambda r: rede.append(r.url))
        pagina.goto(url, wait_until="networkidle")
        assert pagina.locator("h1").is_visible()
        assert pagina.evaluate("document.documentElement.scrollWidth") == largura
        assert pagina.locator(".lp-hero").evaluate("(el) => el.getBoundingClientRect().width") == largura
        assert pagina.get_by_role("button", name="Buscar vagas").evaluate(
            "(el) => el.getBoundingClientRect().height >= 44 && el.getBoundingClientRect().bottom < innerHeight"
        )
        assert all(urlsplit(r).netloc == urlsplit(url).netloc for r in rede), rede
        assert not any("/get_" in r or "/search_supabase" in r for r in rede), rede
        assert pagina.get_by_role("navigation", name="Provas e gabaritos de 2025 por série").get_by_role("link").count() == 3
        assert pagina.locator(".lp-hero").get_by_role("link", name="Abrir calculadora").is_visible()
        assert pagina.locator(".home-agenda h2").is_visible()
        impacto = pagina.locator("#monitoria .lp-monitoria-impacto")
        assert impacto.is_visible() and "mais de 200 alunos" in impacto.inner_text()
        assert "balanço informado pelo Meu Provão" in impacto.inner_text()
        assert pagina.locator(".ferramentas").count() == 0
        pagina.close()

    pagina = chromium.new_page(
        viewport={"width": 360, "height": 800},
        is_mobile=True, has_touch=True, java_script_enabled=False
    )
    pagina.goto(url, wait_until="domcontentloaded")
    assert pagina.get_by_role("heading", name="Planeje sua próxima prova.").is_visible()
    assert pagina.locator("#monitoria .lp-monitoria-impacto").is_visible()
    pagina.get_by_label("Seriado I · 2025").fill("52")
    pagina.get_by_label("Seriado II · 2026").fill("55")
    pagina.get_by_role("button", name="Planejar minha terceira prova").click()
    assert pagina.locator("#p1").input_value() == "52"
    assert pagina.locator("#p2").input_value() == "55"
    assert pagina.locator('#cenario input[name=coorte]').input_value() == "regular_2027"
    pagina.get_by_text("Como ler os acertos e as referências", exact=True).click()
    pagina.get_by_text("Ver a faixa de acertos na etapa seguinte", exact=False).click()
    assert "46 a 66" in pagina.locator("#resultado").inner_text()
    assert not urlsplit(pagina.url).query
    pagina.goto(url)
    pagina.get_by_label("Curso, cidade ou faculdade").fill("USP São Carlos")
    pagina.get_by_role("button", name="Buscar vagas").click()
    pagina.wait_for_url("**/cursos-e-vagas?**")
    assert urlsplit(pagina.url).fragment == "resultado-ofertas"
    assert parse_qs(urlsplit(pagina.url).query)["q"] == ["USP São Carlos"]
    assert "São Carlos" in pagina.locator("main").inner_text()
    pagina.close()
    print("Home: 320–1.280 px, zero requisições externas/AJAX iniciais, links e busca sem JS.")



if __name__ == "__main__":
    url = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    with sync_playwright() as pw:
        opcoes = {"executable_path": os.environ["CHROMIUM_PATH"]} if "CHROMIUM_PATH" in os.environ else {}
        browser = pw.chromium.launch(**opcoes)
        rotas(browser, url)
        browser.close()
