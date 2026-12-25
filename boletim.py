"""Depois do boletim: onde a nota fica entre os aprovados que contaram a sua e o que fazer em cada caso."""
from datetime import date

from flask import make_response, render_template, request

from analises import analises
from chamadas import panorama
from edicao import AREA_ESTUDANTE, PORTAL, agenda_edicao, eventos_ingresso, relogio_brasilia
from metricas_produto import ORIGENS_MONITORIA, registrar
from regras_provao import decimal_valido
from relatos_de_nota import faixa_da_nota, faixas_de_relatos, texto_faixa


def _lugar(nota, indice, faixa):
    """Posição no gráfico, em colunas: a nota anda dentro da própria faixa."""
    return indice + .22 + .56 * float(nota - faixa["de"]) / (faixa["ate"] - faixa["de"])


def _situacao(hoje):
    """A situação que mais gente vive naquele dia já vem aberta."""
    return "errada" if hoje < date(2027, 1, 18) else "chamado" if hoje < date(2027, 1, 26) else "espera"


@analises.route("/nota-final", methods=("GET", "POST"))
def nota_final():
    """A nota do boletim entra só no corpo do POST e não é guardada."""
    request.max_content_length = 2048
    digitada = request.form.get("nota", "").strip()[:8]
    nota = decimal_valido(digitada) if digitada else None
    erro = request.method == "POST" and nota is None
    relatos = faixas_de_relatos()
    faixa = faixa_da_nota(nota, relatos["faixas"]) if nota is not None and relatos else None
    hoje = relogio_brasilia().date()
    boletim = next(e.inicio for e in agenda_edicao()[0] if e.ancora == "resultado-vunesp")
    p = panorama()
    pagina = render_template(
        "nota_final.html", digitada=digitada.replace(".", ","), nota=nota, erro=erro, relatos=relatos,
        texto_faixa=texto_faixa, faixa=faixa, lugar=None if faixa is None else _lugar(nota, faixa, relatos["faixas"][faixa]),
        faltam=(boletim - hoje).days, situacao=_situacao(hoje), datas=eventos_ingresso(2027, 1, hoje)[0],
        andou=dict(p, cem=round(100 * p["andaram"] / p["ligados"])), area=AREA_ESTUDANTE, portal=PORTAL)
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
