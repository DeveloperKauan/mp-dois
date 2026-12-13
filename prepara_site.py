"""Site independente via gunicorn 'prepara_site:criar_app()' ou montado no portal."""
import os
from flask import Flask, jsonify, redirect, render_template, request, send_from_directory

from canais_editoriais import canais_do_projeto
from metricas_produto import registrar
from treino import REVISAO, RODADAS

ITENS = sum(RODADAS + REVISAO, ())


def configurar(app, portal=""):
    @app.get("/prepara")
    def prepara():
        itens = [dict(tema=q.tema, texto=q.enunciado, opcoes=q.alternativas,
                      disciplina=q.disciplina) for q in ITENS]
        return render_template("prepara.html", itens=itens, portal=portal,
                               canais_projeto=canais_do_projeto(app.config))

    @app.get("/prepara-sw.js")
    def prepara_offline():
        return send_from_directory(app.static_folder, "prepara/sw.js", max_age=0)

    @app.post("/prepara/corrigir")
    def corrigir():
        request.max_content_length = 512
        item = request.form.get("item", type=int)
        resposta = request.form.get("resposta", type=int)
        if item not in range(len(ITENS)) or resposta not in range(4):
            result = jsonify(erro="Escolha uma alternativa.")
            result.status_code = 400
        else:
            registrar("treino_corrigido", "diagnostico" if item < sum(map(len, RODADAS)) else "revisao")
            q = ITENS[item]
            result = jsonify(correta=q.gabarito, explicacao=q.explicacao, tarefa=q.tarefa)
        result.headers.update({"Cache-Control": "private, no-store", "X-Robots-Tag": "noindex"})
        return result


def criar_app():
    site = Flask(__name__)
    site.config["MONITORIA_WHATSAPP_URL"] = os.environ.get("MONITORIA_WHATSAPP_URL")
    configurar(site, "https://mp-dois.onrender.com")
    site.add_url_rule("/", "inicio", lambda: redirect("/prepara"))
    return site
