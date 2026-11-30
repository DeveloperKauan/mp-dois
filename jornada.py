"""Passagens públicas entre as ferramentas, sem login nem envio de notas."""
from flask import render_template, request

from analises import ANOS, analises, itens_comparaveis

SERIES = tuple(f"EM-{n}ª série" for n in (1, 2, 3))


@analises.app_template_global()
def contexto_prova():
    """Leva os acertos da consulta, não uma nota oficial nem dados de boletim."""
    ano = request.args.get("ano", "")
    serie = request.args.get("serie", "")
    acertos = request.args.get("acertos", type=int)
    if ano in ANOS and serie in SERIES and acertos is not None:
        if 0 <= acertos <= sum(itens_comparaveis(ano, serie).values()):
            return {"ano": ano, "serie": serie, "acertos": acertos}
    return {}


@analises.get("/guia-do-provao")
def jornada():
    return render_template("jornada.html")
