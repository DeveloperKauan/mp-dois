from playwright.sync_api import sync_playwright
from urllib.parse import urlsplit
from statistics import median
from pathlib import Path
import json
import os
from argparse import ArgumentParser
p = ArgumentParser()
p.add_argument('--chromium', default=os.environ.get('CHROMIUM_PATH'))
p.add_argument('--antes', default='http://127.0.0.1:8765')
p.add_argument('--depois', default='http://127.0.0.1:8766')
p.add_argument('--repeticoes', default=5, type=int)
p.add_argument('--artefatos', type=Path)
args = p.parse_args()

def medir(browser, url, salvar=None):
    # Sinal de 3G simulado, sem cache. As fontes externas permanecem liberadas quando
    # o ambiente fornece acesso; o resumo primário conta somente corpos da origem.
    page = browser.new_page(viewport={'width': 360, 'height': 800}, is_mobile=True, has_touch=True)
    cdp = page.context.new_cdp_session(page)
    cdp.send('Network.enable')
    cdp.send('Network.setCacheDisabled', {'cacheDisabled': True})
    cdp.send('Network.emulateNetworkConditions', {
        'offline': False, 'latency': 150, 'downloadThroughput': 20000, 'uploadThroughput': 10000
    })
    chamadas = []
    page.on('request', lambda req: chamadas.append(req.url))
    response = page.goto(url, wait_until='networkidle', timeout=45000)
    assert response and response.ok
    medidas = page.evaluate("""() => {
      const nav = performance.getEntriesByType("navigation")[0].toJSON();
      const req = performance.getEntriesByType("resource").map(x => x.toJSON());
      const local = [nav,...req].filter(x => new URL(x.name).origin === location.origin);
      return {
         corpos: Object.fromEntries(local.map(x => [new URL(x.name).pathname,x.encodedBodySize])),
         total: local.reduce((n,x) => n+x.encodedBodySize,0),
         dom: Math.round(nav.domContentLoadedEventEnd),
         fcp: Math.round(performance.getEntriesByName("first-contentful-paint")[0]?.startTime || 0),
         largura: document.documentElement.scrollWidth
      };
    }""")
    medidas['origem'] = sorted(urlsplit(x).path for x in chamadas if x.startswith(url + "/"))
    medidas['externas'] = sorted({urlsplit(x).hostname for x in chamadas if not x.startswith(url + "/")})
    if salvar:
        page.screenshot(path=str(salvar), full_page=True)
    page.close()
    return medidas

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=args.chromium, args=["--no-sandbox","--no-zygote","--disable-dev-shm-usage"])
    for nome, url in [("antes", args.antes),("depois",args.depois)]:
        resumo = []
        for i in range(args.repeticoes):
            imagem = args.artefatos / f'provao-{nome}-360.png' if i==0 and args.artefatos else None
            resumo.append(medir(b,url,imagem))
        r = resumo[0]
        r.update({f"{k}_mediana":median(p[k] for p in resumo) for k in ('total','dom','fcp')})
        # O favicon automático não entra na API Resource Timing em todas as versões.
        print(nome, json.dumps(r, ensure_ascii=False), flush=True)
