"""Métricas de alcance. Contadores por dia, sem identificadores de visitante ou texto livre."""
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
import os
import re
import secrets
import sqlite3

from flask import Response, jsonify, render_template, request

from seo import DOMINIO_PADRAO
from tempo import BRASILIA

PAGINAS = {
    "index_page": "capa", "agenda": "agenda", "monitoria": "monitoria", "novidades": "noticias",
    "guia_provao": "provao", "sobre_page": "sobre", "guia_vestibulares": "vestibulares",
    "analises.calculadora": "calculadora", "media_enem": "enem", "analises.cursos": "cursos",
    "analises.ficha": "ficha", "comparar_cursos": "comparacao", "nota_corte": "corte",
    "acervo_vestibulares": "provas", "analises.jornada": "estudo", "analises.estudar_material": "material",
    "analises.painel": "analises", "analises.materia_30": "acertos", "prepara": "plano",
}
ORIGENS = {"interno", "sem_origem", "google", "bing", "outro_buscador", "ia", "instagram", "tiktok",
           "whatsapp", "youtube", "linktree", "antigo", "outros"}
ACOES = {"vista", "clicou_calculadora", "clicou_cursos", "clicou_ficha", "clicou_agenda",
         "clicou_estudo", "clicou_monitoria", "clicou_grupo", "clicou_vunesp", "clicou_provao"}
ESPECIFICAS = {"calculadora": {"iniciou", "resultado"}, "enem": {"iniciou", "resultado"},
               "cursos": {"busca_ok", "busca_vazia"}}
TABELA = """CREATE TABLE IF NOT EXISTS alcance (
    dia TEXT, versao TEXT, pagina TEXT, origem TEXT, tela TEXT, acao TEXT, total INTEGER,
    PRIMARY KEY (dia, versao, pagina, origem, tela, acao)) WITHOUT ROWID"""
PRAZO = 90


def _dia():
    return datetime.now(BRASILIA).date()


def _desde():
    return (_dia() - timedelta(days=PRAZO - 1)).isoformat()


def _valido(d):
    if not isinstance(d, list) or len(d) != 4 or not all(isinstance(x, str) for x in d):
        return False
    pagina, origem, tela, acao = d
    return (pagina in PAGINAS.values() and origem in ORIGENS and tela in ("pequena", "grande")
            and (acao in ACOES or acao in ESPECIFICAS.get(pagina, ())))


def _guardar(arquivo, linha):
    # Uma linha por combinação. O índice começa pelo dia, inclusive para a limpeza.
    with closing(sqlite3.connect(arquivo, timeout=0.25)) as db, db:
        db.execute(TABELA)
        db.execute("DELETE FROM alcance WHERE dia < ?", (_desde(),))
        db.execute("""INSERT INTO alcance VALUES (?,?,?,?,?,?,1)
                      ON CONFLICT DO UPDATE SET total=total+1""", linha)


def _ler(arquivo):
    with closing(sqlite3.connect(arquivo, timeout=1)) as db, db:
        db.execute(TABELA)
        db.execute("DELETE FROM alcance WHERE dia < ?", (_desde(),))
        return db.execute("SELECT dia,versao,pagina,origem,tela,acao,total FROM alcance ORDER BY dia").fetchall()


def configurar(app):
    cfg = app.config
    cfg["USO_ATIVO"] = (os.environ.get("PROVAO_METRICAS", "0") == "1"
                        and os.environ.get("PROVAO_INDEXAVEL") != "0")
    cfg["USO_ORIGEM"] = os.environ.get("PROVAO_URL_PUBLICA", DOMINIO_PADRAO).rstrip("/")
    ga = os.environ.get("GOOGLE_ANALYTICS_ID", "").strip()
    cfg["GA4_ID"] = ga if re.fullmatch(r"G-[A-Z0-9]{6,20}", ga) else ""
    cfg["USO_TOKEN"] = os.environ.get("PROVAO_METRICAS_TOKEN", "")
    cfg["USO_BANCO"] = os.environ.get("PROVAO_METRICAS_DB") or str(Path(app.instance_path) / "alcance.sqlite3")
    versao = os.environ.get("RENDER_GIT_COMMIT", "")
    versao = versao[:12] if re.fullmatch("[0-9a-f]{40}", versao) else "local"
    if cfg["USO_ATIVO"]:
        try:
            Path(cfg["USO_BANCO"]).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        except OSError:
            app.logger.warning("mp_uso_banco_indisponivel")

    def elegivel():
        return (cfg["USO_ATIVO"] and request.headers.get("DNT") != "1" and request.headers.get("Sec-GPC") != "1"
                and request.host.lower() == cfg["USO_ORIGEM"].split("://")[-1].lower())

    @app.context_processor
    def grupo_de_uso():
        pagina = PAGINAS.get(request.endpoint) if elegivel() and request.method == "GET" else None
        return {"pagina_uso": pagina}

    @app.after_request
    def privada(r):
        if request.endpoint in ("contar_uso", "resumo_uso", "painel_alcance"):
            r.headers.update({"Cache-Control": "private, no-store", "Referrer-Policy": "no-referrer",
                              "X-Robots-Tag": "noindex, nofollow", "X-Frame-Options": "DENY"})
            if request.endpoint == "painel_alcance":
                r.headers["Content-Security-Policy"] = (
                    "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        elif r.mimetype == "text/html" and cfg["USO_ATIVO"]:
            r.vary.update(("DNT", "Sec-GPC"))
        return r

    @app.post("/eventos/uso")
    def contar_uso():
        if not elegivel():
            return "", 204
        if request.headers.get("Origin") != cfg["USO_ORIGEM"] or request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin":
            return "", 403
        if request.args or request.mimetype != "application/json" or not 0 < (request.content_length or 0) <= 128:
            return "", 400
        dados = request.get_json(silent=True)
        if not _valido(dados):
            return "", 400
        linha = [_dia().isoformat(), versao, *dados]
        # Também funciona com vários workers e após uma troca de instância. Só imprimir valores da lista fechada.
        print("mp_uso_v1 " + " ".join(linha), flush=True)
        try:
            _guardar(cfg["USO_BANCO"], linha)
        except sqlite3.Error:
            app.logger.warning("mp_uso_banco_indisponivel")
        return "", 204

    @app.get("/medicao-google")
    def medicao_google():
        # Contêiner sem formulários, texto de alunos, links ou histórico de navegação.
        if (not elegivel() or not cfg["GA4_ID"] or request.args
                or request.headers.get("Sec-Fetch-Dest") != "iframe"
                or request.headers.get("Sec-Fetch-Site") != "same-origin"):
            return Response(status=404, headers={"X-Robots-Tag": "noindex"})
        return Response(render_template("medicao_google.html"), headers={
            "X-Robots-Tag": "noindex", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
            "X-Frame-Options": "SAMEORIGIN", "Content-Security-Policy": "frame-ancestors 'self'; base-uri 'none'"})

    @app.get("/alcance")
    def painel_alcance():
        return render_template("alcance.html", ativo=cfg["USO_ATIVO"], acesso=len(cfg["USO_TOKEN"]) >= 32)

    @app.get("/api/alcance")
    def resumo_uso():
        token = cfg["USO_TOKEN"]
        if len(token) < 32:
            return Response(status=404)
        if request.args or not secrets.compare_digest(request.headers.get("Authorization", "").encode(),
                                                       ("Bearer " + token).encode()):
            return Response(status=403)
        try:
            return jsonify(_ler(cfg["USO_BANCO"]))
        except sqlite3.Error:
            return Response(status=503)
