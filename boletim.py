"""Depois do boletim: onde a nota fica entre os aprovados que contaram a sua e como funcionam as chamadas."""
from flask import make_response, render_template, request

from analises import analises
from edicao import AREA_ESTUDANTE, PORTAL, eventos_ingresso
from metricas_produto import ORIGENS_MONITORIA, registrar
from regras_provao import decimal_valido
from relatos_de_nota import faixa_da_nota, faixas_de_relatos, texto_faixa


@analises.route("/nota-final", methods=("GET", "POST"))
def nota_final():
    """A nota do boletim entra só no corpo do POST e não é guardada."""
    request.max_content_length = 2048
    digitada = request.form.get("nota", "").strip()[:8]
    nota = decimal_valido(digitada) if digitada else None
    erro = "Use a nota final do boletim, de 0 a 100." if request.method == "POST" and nota is None else None
    relatos = faixas_de_relatos()
    pagina = render_template(
        "nota_final.html", digitada=digitada, nota=nota, erro=erro, relatos=relatos, texto_faixa=texto_faixa,
        faixa=faixa_da_nota(nota, relatos["faixas"]) if nota is not None and relatos else None,
        datas=eventos_ingresso(2027, 1)[0], area=AREA_ESTUDANTE, portal=PORTAL)
    if request.method == "GET":
        return pagina
    return make_response(pagina, 400 if erro else 200)


@analises.post("/eventos/monitoria")
def evento_monitoria():
    evento = request.form.get("evento")
    origem = request.form.get("origem")
    if evento not in ("convite_visto", "grupo_aberto") or origem not in ORIGENS_MONITORIA:
        return "", 400
    registrar("convite_aberto" if evento == "grupo_aberto" else "convite_visto", origem)
    return "", 204
