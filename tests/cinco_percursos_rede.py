"""Jornadas de aceite em laboratório, na rede lenta e com armazenamento descartável."""
import argparse
from contextlib import closing
import os
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic

from playwright.sync_api import expect, sync_playwright

# Nenhum dos percursos pode usar o banco real.
os.environ.pop("SUPABASE_URL", None)
os.environ.pop("SUPABASE_ANON_KEY", None)

from browser_cenario_oficina import percurso as cenario  # noqa: E402
from browser_comunidade import verificar as apoio  # noqa: E402
from browser_ficha_comparar import percurso as ofertas  # noqa: E402
from browser_formulario_relato import percurso as relato, PerdeuResposta, RelatosSQLite, app, make_server  # noqa: E402
from browser_opcoes_ingresso import verificar as ingresso  # noqa: E402
from browser_temas import verificar as materiais  # noqa: E402


class RedeLenta:
    def __init__(self, browser):
        self.browser = browser

    def new_page(self, *args, **kwargs):
        pagina = self.browser.new_page(*args, **kwargs)
        cdp = pagina.context.new_cdp_session(pagina)
        cdp.send("Network.enable")
        cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
        cdp.send("Network.emulateNetworkConditions", {
            "offline": False, "latency": 150, "downloadThroughput": 200_000, "uploadThroughput": 93_750,
        })
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        pagina.set_default_timeout(15_000)
        return pagina


def confirmar_coleta(browser, url, js, arq):
    relato(browser, url, js)
    with closing(sqlite3.connect(arq)) as db:
        assert db.execute("SELECT count(*) FROM relatorio_privado").fetchone() == (1,)
    app.extensions.pop("relatos_armazenamento_verificado")
    pagina = browser.new_page(viewport={"width": 360, "height": 820}, java_script_enabled=js)
    try:
        resposta = pagina.goto(url + "/formulario?oferta=6a1ee0bdb1bc744f")
        assert resposta.status == 200
        sem_banco = pagina.request.post(url + "/formulario", form={}, headers={"Origin": url})
        assert sem_banco.status == 503 and 'id="recibo"' not in sem_banco.text()
        expect(pagina.get_by_role("heading", name="Envio indisponível por enquanto")).to_be_visible()
        expect(pagina.locator("#recibo")).to_have_count(0)
        pagina.get_by_role("link", name="Consultar cursos e notas").click()
        expect(pagina.get_by_role("heading", name="Cursos e notas")).to_be_visible()
    finally:
        pagina.close()


def estudo_e_apoio(browser, url, js):
    materiais(browser, url, 360, js)
    apoio(browser, url, 360, js)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--js", choices=("ambos", "ligado", "desligado"), default="ambos")
    parser.add_argument("--percurso", choices=range(1, 6), type=int, action="append")
    args = parser.parse_args()
    modos = {"ambos": (False, True), "ligado": (True,), "desligado": (False,)}[args.js]
    expect.set_options(timeout=12_000)
    app.config["PROVAO_RELATOS_SEGREDO"] = b"L" * 32  # fixture, nunca serviço hospedado
    servidor = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{servidor.server_port}"
    try:
        with TemporaryDirectory() as tmp, sync_playwright() as pw:
            browser = RedeLenta(pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH")))
            for js in modos:
                arq = Path(tmp) / f"sintetico-{js}.sqlite"
                arq.touch(mode=0o600)
                app.extensions["relatos_armazenamento_verificado"] = PerdeuResposta(RelatosSQLite(arq))
                roteiros = (
                    ("cenário–redação–oferta", lambda: cenario(browser, url, 360, js)),
                    ("ingresso e opções", lambda: ingresso(browser, url, 360, js, None)),
                    ("comparação de duas ofertas", lambda: ofertas(browser, url, 360, js)),
                    ("formulário e recuperação", lambda: confirmar_coleta(browser, url, js, arq)),
                    ("materiais por série e disciplina", lambda: estudo_e_apoio(browser, url, js)),
                )
                for indice, (nome, executar) in enumerate(roteiros, 1):
                    if args.percurso and indice not in args.percurso:
                        continue
                    inicio = monotonic()
                    executar()
                    print(f"OK · {nome} · 360 px · JS={js} · {monotonic()-inicio:.2f} s (automação)", flush=True)
            browser.browser.close()
    finally:
        app.extensions.pop("relatos_armazenamento_verificado", None)
        servidor.shutdown()
        thread.join()


if __name__ == "__main__":
    main()
