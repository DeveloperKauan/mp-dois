"""Passagens públicas entre as ferramentas, sem login nem envio de notas."""
from flask import current_app, redirect, render_template, request, url_for

from analises import ANOS, analises, itens_comparaveis

SERIES = tuple(f"EM-{n}ª série" for n in (1, 2, 3))
SECOES_GUIA = {
    "estudos": ("guias-de-estudo", "Guias de estudo", "cartilhas.html"),
    "vestibulares": ("vestibulares", "Vestibulares", "vestibulares.html"),
    "edital": ("edital", "Editais", "visualizador_pdf.html"),
    "redacao": ("redacao", "Redação", "redacoes.html"),
    "leituras": ("leituras", "Leituras", "blog.html"),
    "apoio": ("apoio", "Links úteis", "links.html"),
}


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


def redirecionar_guia(secao):
    """Não define fragmento: o navegador conserva a âncora da URL legada."""
    estado = contexto_prova()
    if secao == "redacao":
        vestibular = request.args.get("vestibular")
        ano = request.args.get("ano", "")
        if vestibular in {"provao", "fuvest", "enem"}:
            estado["vestibular"] = vestibular
        if len(ano) == 4 and ano.startswith("20") and ano.isascii() and ano.isdigit():
            estado["ano"] = ano
    elif secao == "apoio":
        codigo = request.args.get("correcao", "")
        if len(codigo) == 16 and all(c in "0123456789abcdef" for c in codigo):
            estado["correcao"] = codigo
    return redirect(url_for("analises.jornada", secao=secao, **estado), code=301)


@analises.before_request
def alias_cartilhas():
    # Conserva a rota/endpoint já registrado junto da calculadora.
    if request.endpoint == "analises.cartilhas":
        return redirecionar_guia("estudos")


@analises.get("/guia-do-provao")
def jornada():
    from ofertas import catalogo

    secao = request.args.get("secao")
    if secao not in SECOES_GUIA:
        secao = None
    correcao = catalogo().get(request.args.get("correcao")) if request.args.get("correcao") else None
    if correcao and not secao:
        secao = "apoio"
    ordem = ([secao] if secao else []) + [s for s in SECOES_GUIA if s != secao]
    return render_template(
        "jornada.html", secoes=SECOES_GUIA, ordem=ordem, secao=secao, correcao=correcao,
        relatos_disponiveis=current_app.config.get("PROVAO_RELATOS_DISPONIVEIS", False),
    )
