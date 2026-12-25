"""A nota do boletim entre as de quem passou, sem guardar a nota de ninguém."""
from flask import redirect, render_template, request, url_for

from analises import analises, comparacao_de_acertos
from edicao import agenda_edicao, relogio_brasilia
from metricas_produto import ORIGENS_MONITORIA, registrar
from regras_provao import decimal_valido
from relatos_de_nota import faixa_da_nota, faixas_de_relatos, texto_faixa


def _lugar(nota, indice, faixa):
    """Posição no gráfico, em colunas: a nota anda dentro da própria faixa."""
    return indice + .22 + .56 * float(nota - faixa["de"]) / (faixa["ate"] - faixa["de"])


def comparacao_da_nota(digitada="", enviado=False):
    """O que a tela mostra da nota final: as faixas dos aprovados e, depois do envio, em qual delas a nota cai."""
    digitada = digitada.strip()[:8]
    nota = decimal_valido(digitada) if digitada else None
    relatos = faixas_de_relatos()
    faixa = faixa_da_nota(nota, relatos["faixas"]) if nota is not None and relatos else None
    boletim = next(e.inicio for e in agenda_edicao()[0] if e.ancora == "resultado-vunesp")
    return dict(digitada=digitada.replace(".", ","), nota=nota, erro_nota=enviado and nota is None, relatos=relatos,
                texto_faixa=texto_faixa, faixa=faixa, lugar=None if faixa is None else _lugar(nota, faixa, relatos["faixas"][faixa]),
                faltam=(boletim - relogio_brasilia().date()).days)


@analises.route("/nota-final", methods=("GET", "POST"))
def nota_final():
    """A nota do boletim entra só no corpo do POST e não é guardada."""
    if request.method == "GET":
        return redirect(url_for("analises.painel", _anchor="boletim"), 301)
    request.max_content_length = 2048
    nota = comparacao_da_nota(request.form.get("nota", ""), True)
    return render_template("analises.html", modo="nota", **comparacao_de_acertos({}), **nota), 400 if nota["erro_nota"] else 200


@analises.post("/eventos/monitoria")
def evento_monitoria():
    evento = request.form.get("evento")
    origem = request.form.get("origem")
    if evento not in ("convite_visto", "grupo_aberto") or origem not in ORIGENS_MONITORIA:
        return "", 400
    registrar("convite_aberto" if evento == "grupo_aberto" else "convite_visto", origem)
    return "", 204
