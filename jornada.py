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
    ano = request.values.get("ano", "")
    serie = request.values.get("serie", "")
    acertos = request.values.get("acertos", type=int)
    if ano not in ANOS_JORNADA or serie not in SERIES or acertos is None or not 0 <= acertos <= 90:
        return {}
    if ano in ANOS and acertos > sum(itens_comparaveis(ano, serie).values()):
        return {}
    contexto = {"ano": ano, "serie": serie, "acertos": acertos}
    expectativa = request.form.get("expectativa", type=int)
    if serie != SERIES[-1] and expectativa is not None and 0 <= expectativa <= 90:
        contexto["expectativa"] = expectativa
    return contexto


def redirecionar_guia(secao):
    """Não define fragmento: o navegador conserva a âncora da URL legada."""
    estado = {k: v for k, v in contexto_prova().items() if k in ("ano", "serie")}
    if secao == "redacao":
        vestibular = request.values.get("vestibular")
        ano = request.values.get("ano", "")
        if vestibular in {"provao", "fuvest", "enem"}:
            estado["vestibular"] = vestibular
        if len(ano) == 4 and ano.startswith("20") and ano.isascii() and ano.isdigit():
            estado["ano"] = ano
    elif secao == "apoio":
        codigo = request.values.get("correcao", "")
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

    secao = request.values.get("secao")
    if secao not in SECOES_GUIA:
        secao = None
    correcao = catalogo().get(request.values.get("correcao")) if request.values.get("correcao") else None
    if correcao and not secao:
        secao = "apoio"
    ordem = ([secao] if secao else []) + [s for s in SECOES_GUIA if s != secao]
    return render_template(
        "jornada.html", secoes=SECOES_GUIA, ordem=ordem, secao=secao, correcao=correcao,
        relatos_disponiveis=current_app.config.get("PROVAO_RELATOS_DISPONIVEIS", False),
    )


ANOS_JORNADA = (*ANOS, "2026")


@analises.post("/meu-resultado")
def resultado_estudante():
    from analises import comparacao, distribuicao
    from calculadora import projecao_historica

    ano = request.form.get("ano")
    serie = request.form.get("serie")
    pontos = request.form.get("acertos", type=int)
    expectativa_raw = request.form.get("expectativa", "").strip()
    expectativa = request.form.get("expectativa", type=int)
    erro = None
    if ano not in ANOS_JORNADA or serie not in SERIES:
        erro = "Escolha o ano e a série da prova."
    elif pontos is None or not 0 <= pontos <= 90:
        erro = "Informe um total inteiro entre 0 e 90 acertos."
    elif expectativa_raw and (expectativa is None or not 0 <= expectativa <= 90):
        erro = "Informe uma expectativa inteira entre 0 e 90 acertos."
    elif expectativa is not None and serie == SERIES[-1]:
        erro = "A terceira série encerra o seriado. Deixe a expectativa para a próxima prova em branco."

    if erro:
        return render_template("resultado_estudante.html", erro=erro, anos=ANOS_JORNADA,
                               series=SERIES, ano_escolhido=ano, serie_escolhida=serie,
                               acertos=request.form.get("acertos"), expectativa=expectativa_raw), 400

    posicao = projecao = None
    limite = None
    if ano in ANOS:
        _, hist, acumulada, total, _ = distribuicao(ano, serie)
        limite = sum(itens_comparaveis(ano, serie).values())
        if pontos <= limite:
            posicao = comparacao(pontos, hist, acumulada, total)
    if expectativa is None and serie != SERIES[-1]:
        projecao = projecao_historica(str(SERIES.index(serie) + 1), pontos)

    return render_template("resultado_estudante.html", ano=ano, serie=serie, acertos=pontos,
                           expectativa=expectativa, posicao=posicao, projecao=projecao, limite=limite,
                           anos=ANOS_JORNADA, series=SERIES, ultima_serie=serie == SERIES[-1])
