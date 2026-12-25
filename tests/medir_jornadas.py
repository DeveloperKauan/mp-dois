"""Mede o orçamento do plano em laboratório, sem tráfego ou dados de alunos."""
import argparse
import json
import os
from statistics import median
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROTAS = ("/", "/inicio", "/cursos-e-vagas", "/ofertas/2026/6a1ee0bdb1bc744f", "/calculadora", "/estudar", "/monitoria")

OBSERVADORES = """() => {
  if (window.top !== window) return;
  const m = {lcp: null, cls: 0, valorJanela: 0, inicioJanela: null, ultimo: null};
  window.medidasLaboratorio = m;
  if (PerformanceObserver.supportedEntryTypes.includes('largest-contentful-paint')) {
    new PerformanceObserver(lista => {
      for (const e of lista.getEntries()) m.lcp = e.startTime;
    }).observe({type: 'largest-contentful-paint', buffered: true});
  }
  if (PerformanceObserver.supportedEntryTypes.includes('layout-shift')) {
    new PerformanceObserver(lista => {
      for (const e of lista.getEntries()) {
        if (e.hadRecentInput) continue;
        if (m.ultimo === null || e.startTime - m.ultimo >= 1000 || e.startTime - m.inicioJanela >= 5000) {
          m.inicioJanela = e.startTime;
          m.valorJanela = 0;
        }
        m.ultimo = e.startTime;
        m.valorJanela += e.value;
        m.cls = Math.max(m.cls, m.valorJanela);
      }
    }).observe({type: 'layout-shift', buffered: true});
  }
}"""

EXTRAIR = """() => {
  const nav = performance.getEntriesByType('navigation')[0];
  const recursos = [nav, ...performance.getEntriesByType('resource')]
    .filter(x => x && new URL(x.name).origin === location.origin);
  const js = recursos.filter(x => new URL(x.name).pathname.endsWith('.js'));
  const totais = (xs, chave) => xs.reduce((n, x) => n + x[chave], 0);
  return {
    lcp_ms: window.medidasLaboratorio.lcp,
    cls: window.medidasLaboratorio.cls,
    ttfb_ms: nav.responseStart,
    html_apos_descompressao: nav.decodedBodySize,
    html_corpo_rede: nav.encodedBodySize,
    corpos_origem_rede: totais(recursos,'encodedBodySize'),
    transferencia_origem_com_headers: totais(recursos,'transferSize'),
    js_proprio_corpo_rede: totais(js,'encodedBodySize'),
    largura_documento: document.documentElement.scrollWidth,
  };
}"""


def medir(browser, url, *, cache_quente=False):
    context = browser.new_context(
        viewport={"width": 360, "height": 800}, is_mobile=True, has_touch=True, service_workers="block"
    )
    page = context.new_page()
    cdp = context.new_cdp_session(page)
    try:
        cdp.send("Network.enable")
        cdp.send("Network.setCacheDisabled", {"cacheDisabled": not cache_quente})
        cdp.send("Network.emulateNetworkConditions", {
            "offline": False, "latency": 150, "downloadThroughput": 200_000, "uploadThroughput": 93_750
        })
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        page.add_init_script(f"({OBSERVADORES})();")
        if cache_quente:
            inicial = page.goto(url, wait_until="networkidle", timeout=45_000)
            if not inicial or not inicial.ok:
                raise RuntimeError(f"Falha HTTP ao aquecer {urlsplit(url).path}")
            page.goto("about:blank")
        response = page.goto(url, wait_until="networkidle", timeout=45_000)
        if not response or not response.ok:
            raise RuntimeError(f"Falha HTTP ao medir {urlsplit(url).path}")
        page.evaluate("document.fonts.ready")
        medidas = page.evaluate(EXTRAIR)
        medidas["codificacao_html"] = response.headers.get("content-encoding", "identity")
        return medidas
    finally:
        context.close()


def resumir(amostras):
    resultado = {}
    for chave, primeiro in amostras[0].items():
        if isinstance(primeiro, (int, float)) or primeiro is None:
            valores = [a[chave] for a in amostras if a[chave] is not None]
            if valores:
                resultado[chave] = {"mediana": round(median(valores), 4), "pior": round(max(valores), 4), "n": len(valores)}
        else:
            resultado[chave] = sorted({a[chave] for a in amostras})
    return resultado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("--chromium", default=os.environ.get("CHROMIUM_PATH"))
    parser.add_argument("--repeticoes", type=int, default=5)
    parser.add_argument("--rota", action="append")
    parser.add_argument("--cache-quente", action="store_true")
    args = parser.parse_args()
    if args.repeticoes < 1 or any(not r.startswith("/") or r.startswith("//") for r in args.rota or ROTAS):
        parser.error("Use pelo menos uma repetição e rotas locais absolutas iniciadas por /.")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        for rota in args.rota or ROTAS:
            amostras = [medir(browser, args.base.rstrip("/") + rota, cache_quente=args.cache_quente) for _ in range(args.repeticoes)]
            print(json.dumps({"rota": rota, "natureza": "laboratorio", "cache": "quente" if args.cache_quente else "frio",
                              "resumo": resumir(amostras)}, ensure_ascii=False), flush=True)
        browser.close()


if __name__ == "__main__":
    main()
